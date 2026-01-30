"""
ViewSets para el módulo de Mensajería de Giras.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Q, Max
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from .models import (
    Conversation,
    ConversationMember,
    Message,
    MessageAttachment,
    MessageReaction,
    MessageReadReceipt,
    TypingIndicator,
)
from .serializers import (
    ConversationSerializer,
    ConversationListSerializer,
    ConversationCreateSerializer,
    ConversationMemberSerializer,
    MessageSerializer,
    MessageListSerializer,
    MessageCreateSerializer,
    MessageAttachmentSerializer,
    MessageReactionSerializer,
    MessageReadReceiptSerializer,
    TypingIndicatorSerializer,
    ConversationStatsSerializer,
)


class ConversationViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de conversaciones.

    Endpoints:
        GET    /api/messaging/conversations/              - Listar conversaciones
        POST   /api/messaging/conversations/              - Crear conversación
        GET    /api/messaging/conversations/{uuid}/       - Detalle de conversación
        PUT    /api/messaging/conversations/{uuid}/       - Actualizar conversación
        PATCH  /api/messaging/conversations/{uuid}/       - Actualización parcial
        DELETE /api/messaging/conversations/{uuid}/       - Eliminar conversación
        POST   /api/messaging/conversations/{uuid}/add-members/ - Agregar miembros
        POST   /api/messaging/conversations/{uuid}/remove-member/ - Eliminar miembro
        POST   /api/messaging/conversations/{uuid}/leave/ - Salir de conversación
        POST   /api/messaging/conversations/{uuid}/archive/ - Archivar
        POST   /api/messaging/conversations/{uuid}/unarchive/ - Desarchivar
        POST   /api/messaging/conversations/{uuid}/mark-as-read/ - Marcar como leído
        GET    /api/messaging/conversations/{uuid}/members/ - Listar miembros
        GET    /api/messaging/conversations/direct/       - Conversaciones directas
        GET    /api/messaging/conversations/groups/       - Grupos
        GET    /api/messaging/conversations/stats/        - Estadísticas
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['conversation_type', 'tour', 'is_archived']
    search_fields = ['title', 'description']
    ordering_fields = ['last_message_at', 'created_at']
    ordering = ['-last_message_at']
    lookup_field = 'uuid'

    def get_queryset(self):
        """Filtra conversaciones del usuario."""
        queryset = Conversation.objects.filter(
            members__user=self.request.user
        ).distinct()

        return queryset.select_related('tour', 'created_by').prefetch_related('members', 'members__user')

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action == 'list':
            return ConversationListSerializer
        elif self.action == 'create':
            return ConversationCreateSerializer
        return ConversationSerializer

    def perform_create(self, serializer):
        """Crea la conversación y agrega miembros."""
        from authentication.models import User

        member_ids = serializer.validated_data.pop('member_ids')

        # Crear conversación
        conversation = serializer.save(created_by=self.request.user)

        # Agregar creador como admin
        conversation.add_member(
            user=self.request.user,
            role='admin',
            added_by=self.request.user
        )

        # Agregar otros miembros
        for member_uuid in member_ids:
            try:
                user = User.objects.get(uuid=member_uuid)
                conversation.add_member(
                    user=user,
                    role='member',
                    added_by=self.request.user
                )
            except User.DoesNotExist:
                pass

    @action(detail=True, methods=['post'])
    def add_members(self, request, uuid=None):
        """
        Agrega miembros a la conversación.

        POST /api/messaging/conversations/{uuid}/add-members/
        Body:
            {
                "user_ids": ["uuid1", "uuid2"]
            }
        """
        from authentication.models import User

        conversation = self.get_object()

        # Verificar permisos
        member = conversation.members.filter(user=request.user).first()
        if not member or member.role not in ['admin', 'moderator']:
            return Response(
                {'error': 'No tienes permisos para agregar miembros'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Validar que sea grupo o canal
        if conversation.conversation_type == 'direct':
            return Response(
                {'error': 'No se pueden agregar miembros a conversaciones directas'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user_ids = request.data.get('user_ids', [])
        added_count = 0

        for user_uuid in user_ids:
            try:
                user = User.objects.get(uuid=user_uuid)

                # Verificar que no sea ya miembro
                if not conversation.members.filter(user=user).exists():
                    conversation.add_member(
                        user=user,
                        role='member',
                        added_by=request.user
                    )
                    added_count += 1

            except User.DoesNotExist:
                pass

        serializer = self.get_serializer(conversation)
        return Response({
            'message': f'{added_count} miembro(s) agregado(s)',
            'conversation': serializer.data
        })

    @action(detail=True, methods=['post'])
    def remove_member(self, request, uuid=None):
        """
        Elimina un miembro de la conversación.

        POST /api/messaging/conversations/{uuid}/remove-member/
        Body:
            {
                "user_id": "uuid-del-usuario"
            }
        """
        from authentication.models import User

        conversation = self.get_object()

        # Verificar permisos
        member = conversation.members.filter(user=request.user).first()
        if not member or member.role not in ['admin', 'moderator']:
            return Response(
                {'error': 'No tienes permisos para eliminar miembros'},
                status=status.HTTP_403_FORBIDDEN
            )

        user_uuid = request.data.get('user_id')
        if not user_uuid:
            return Response(
                {'error': 'Se requiere user_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = User.objects.get(uuid=user_uuid)
            conversation.remove_member(user)

            serializer = self.get_serializer(conversation)
            return Response({
                'message': 'Miembro eliminado exitosamente',
                'conversation': serializer.data
            })

        except User.DoesNotExist:
            return Response(
                {'error': 'Usuario no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'])
    def leave(self, request, uuid=None):
        """
        El usuario sale de la conversación.

        POST /api/messaging/conversations/{uuid}/leave/
        """
        conversation = self.get_object()

        # No se puede salir de conversaciones directas
        if conversation.conversation_type == 'direct':
            return Response(
                {'error': 'No puedes salir de conversaciones directas'},
                status=status.HTTP_400_BAD_REQUEST
            )

        conversation.remove_member(request.user)

        return Response({
            'message': 'Has salido de la conversación'
        })

    @action(detail=True, methods=['post'])
    def archive(self, request, uuid=None):
        """
        Archiva la conversación.

        POST /api/messaging/conversations/{uuid}/archive/
        """
        conversation = self.get_object()
        conversation.is_archived = True
        conversation.save(update_fields=['is_archived'])

        serializer = self.get_serializer(conversation)
        return Response({
            'message': 'Conversación archivada',
            'conversation': serializer.data
        })

    @action(detail=True, methods=['post'])
    def unarchive(self, request, uuid=None):
        """
        Desarchiva la conversación.

        POST /api/messaging/conversations/{uuid}/unarchive/
        """
        conversation = self.get_object()
        conversation.is_archived = False
        conversation.save(update_fields=['is_archived'])

        serializer = self.get_serializer(conversation)
        return Response({
            'message': 'Conversación desarchivada',
            'conversation': serializer.data
        })

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, uuid=None):
        """
        Marca todos los mensajes de la conversación como leídos.

        POST /api/messaging/conversations/{uuid}/mark-as-read/
        """
        conversation = self.get_object()
        conversation.mark_as_read_for_user(request.user)

        return Response({
            'message': 'Conversación marcada como leída'
        })

    @action(detail=True, methods=['get'])
    def members(self, request, uuid=None):
        """
        Lista los miembros de la conversación.

        GET /api/messaging/conversations/{uuid}/members/
        """
        conversation = self.get_object()
        members = conversation.members.all()

        serializer = ConversationMemberSerializer(members, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def direct(self, request):
        """
        Lista conversaciones directas.

        GET /api/messaging/conversations/direct/
        """
        conversations = self.get_queryset().filter(conversation_type='direct')

        page = self.paginate_queryset(conversations)
        if page is not None:
            serializer = self.get_serializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(conversations, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def groups(self, request):
        """
        Lista grupos y canales.

        GET /api/messaging/conversations/groups/
        """
        conversations = self.get_queryset().filter(
            conversation_type__in=['group', 'channel']
        )

        page = self.paginate_queryset(conversations)
        if page is not None:
            serializer = self.get_serializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(conversations, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Estadísticas de conversaciones.

        GET /api/messaging/conversations/stats/
        """
        from datetime import timedelta

        queryset = self.get_queryset()

        total_conversations = queryset.count()

        conversations_by_type = dict(
            queryset.values('conversation_type').annotate(
                count=Count('id')
            ).values_list('conversation_type', 'count')
        )

        # Total de mensajes
        total_messages = Message.objects.filter(
            conversation__in=queryset
        ).count()

        # Mensajes de hoy
        today = timezone.now().date()
        messages_today = Message.objects.filter(
            conversation__in=queryset,
            created_at__date=today
        ).count()

        # Conversaciones más activas
        most_active = list(
            queryset.annotate(
                message_count=Count('messages')
            ).order_by('-message_count')[:5].values(
                'uuid', 'title', 'message_count'
            )
        )

        # Total de mensajes no leídos
        unread_total = sum(
            conv.get_unread_count_for_user(request.user)
            for conv in queryset
        )

        stats_data = {
            'total_conversations': total_conversations,
            'conversations_by_type': conversations_by_type,
            'total_messages': total_messages,
            'messages_today': messages_today,
            'most_active_conversations': most_active,
            'unread_total': unread_total,
        }

        serializer = ConversationStatsSerializer(stats_data)
        return Response(serializer.data)


class MessageViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de mensajes.

    Endpoints:
        GET    /api/messaging/messages/                - Listar mensajes
        POST   /api/messaging/messages/                - Enviar mensaje
        GET    /api/messaging/messages/{uuid}/         - Detalle de mensaje
        PUT    /api/messaging/messages/{uuid}/         - Actualizar mensaje
        PATCH  /api/messaging/messages/{uuid}/         - Actualización parcial
        DELETE /api/messaging/messages/{uuid}/         - Eliminar mensaje
        POST   /api/messaging/messages/{uuid}/react/   - Reaccionar a mensaje
        DELETE /api/messaging/messages/{uuid}/unreact/ - Quitar reacción
        GET    /api/messaging/messages/{uuid}/replies/ - Ver respuestas
        POST   /api/messaging/messages/{uuid}/mark-as-read/ - Marcar como leído
        GET    /api/messaging/messages/search/         - Buscar mensajes
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['conversation', 'sender', 'message_type']
    search_fields = ['content']
    ordering_fields = ['created_at']
    ordering = ['created_at']
    lookup_field = 'uuid'

    def get_queryset(self):
        """Filtra mensajes de conversaciones del usuario."""
        # Solo mensajes de conversaciones donde el usuario es miembro
        queryset = Message.objects.filter(
            conversation__members__user=self.request.user
        ).distinct()

        # Filtrar mensajes no eliminados
        queryset = queryset.filter(is_deleted=False)

        return queryset.select_related(
            'conversation', 'sender', 'parent_message'
        ).prefetch_related('attachments', 'reactions', 'read_receipts')

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action == 'list':
            return MessageListSerializer
        elif self.action == 'create':
            return MessageCreateSerializer
        return MessageSerializer

    def perform_create(self, serializer):
        """Crea el mensaje."""
        serializer.save(sender=self.request.user)

    def perform_update(self, serializer):
        """Actualiza el mensaje y marca como editado."""
        message = serializer.save()
        message.mark_as_edited()

    @action(detail=True, methods=['post'])
    def react(self, request, uuid=None):
        """
        Agrega una reacción al mensaje.

        POST /api/messaging/messages/{uuid}/react/
        Body:
            {
                "emoji": "👍"
            }
        """
        message = self.get_object()
        emoji = request.data.get('emoji')

        if not emoji:
            return Response(
                {'error': 'Se requiere emoji'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Crear o actualizar reacción
        reaction, created = MessageReaction.objects.get_or_create(
            message=message,
            user=request.user,
            emoji=emoji
        )

        serializer = MessageReactionSerializer(reaction)
        return Response({
            'message': 'Reacción agregada' if created else 'Reacción actualizada',
            'reaction': serializer.data
        })

    @action(detail=True, methods=['delete'])
    def unreact(self, request, uuid=None):
        """
        Elimina una reacción del mensaje.

        DELETE /api/messaging/messages/{uuid}/unreact/?emoji=👍
        """
        message = self.get_object()
        emoji = request.query_params.get('emoji')

        if not emoji:
            return Response(
                {'error': 'Se requiere emoji'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Eliminar reacción
        deleted_count = MessageReaction.objects.filter(
            message=message,
            user=request.user,
            emoji=emoji
        ).delete()[0]

        if deleted_count > 0:
            return Response({'message': 'Reacción eliminada'})
        else:
            return Response(
                {'error': 'Reacción no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['get'])
    def replies(self, request, uuid=None):
        """
        Lista las respuestas a un mensaje.

        GET /api/messaging/messages/{uuid}/replies/
        """
        message = self.get_object()
        replies = message.replies.filter(is_deleted=False).order_by('created_at')

        page = self.paginate_queryset(replies)
        if page is not None:
            serializer = MessageSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = MessageSerializer(replies, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, uuid=None):
        """
        Marca el mensaje como leído.

        POST /api/messaging/messages/{uuid}/mark-as-read/
        """
        message = self.get_object()

        # Crear recibo de lectura
        receipt, created = MessageReadReceipt.objects.get_or_create(
            message=message,
            user=request.user
        )

        return Response({
            'message': 'Mensaje marcado como leído'
        })

    @action(detail=False, methods=['get'])
    def search(self, request):
        """
        Busca mensajes por contenido.

        GET /api/messaging/messages/search/?q=texto
        """
        query = request.query_params.get('q', '')

        if not query or len(query) < 3:
            return Response(
                {'error': 'La búsqueda debe tener al menos 3 caracteres'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Buscar en mensajes
        messages = self.get_queryset().filter(
            content__icontains=query
        ).order_by('-created_at')[:50]

        serializer = MessageListSerializer(messages, many=True)
        return Response(serializer.data)


class TypingIndicatorViewSet(viewsets.GenericViewSet):
    """
    ViewSet para indicadores de escritura.

    Endpoints:
        POST   /api/messaging/typing/start/  - Iniciar escritura
        POST   /api/messaging/typing/stop/   - Detener escritura
        GET    /api/messaging/typing/{conversation_uuid}/ - Ver quién está escribiendo
    """

    permission_classes = [IsAuthenticated]
    serializer_class = TypingIndicatorSerializer

    @action(detail=False, methods=['post'])
    def start(self, request):
        """
        Indica que el usuario comenzó a escribir.

        POST /api/messaging/typing/start/
        Body:
            {
                "conversation_uuid": "uuid-de-conversacion"
            }
        """
        conversation_uuid = request.data.get('conversation_uuid')

        if not conversation_uuid:
            return Response(
                {'error': 'Se requiere conversation_uuid'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            conversation = Conversation.objects.get(uuid=conversation_uuid)

            # Verificar que sea miembro
            if not conversation.members.filter(user=request.user).exists():
                return Response(
                    {'error': 'No eres miembro de esta conversación'},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Crear o actualizar indicador
            indicator, created = TypingIndicator.objects.update_or_create(
                conversation=conversation,
                user=request.user
            )

            return Response({
                'message': 'Indicador de escritura activado'
            })

        except Conversation.DoesNotExist:
            return Response(
                {'error': 'Conversación no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['post'])
    def stop(self, request):
        """
        Indica que el usuario dejó de escribir.

        POST /api/messaging/typing/stop/
        Body:
            {
                "conversation_uuid": "uuid-de-conversacion"
            }
        """
        conversation_uuid = request.data.get('conversation_uuid')

        if not conversation_uuid:
            return Response(
                {'error': 'Se requiere conversation_uuid'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            conversation = Conversation.objects.get(uuid=conversation_uuid)

            # Eliminar indicador
            TypingIndicator.objects.filter(
                conversation=conversation,
                user=request.user
            ).delete()

            return Response({
                'message': 'Indicador de escritura desactivado'
            })

        except Conversation.DoesNotExist:
            return Response(
                {'error': 'Conversación no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['get'], url_path='(?P<conversation_uuid>[^/.]+)')
    def get_typing_users(self, request, conversation_uuid=None):
        """
        Lista usuarios que están escribiendo.

        GET /api/messaging/typing/{conversation_uuid}/
        """
        from datetime import timedelta

        try:
            conversation = Conversation.objects.get(uuid=conversation_uuid)

            # Verificar que sea miembro
            if not conversation.members.filter(user=request.user).exists():
                return Response(
                    {'error': 'No eres miembro de esta conversación'},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Obtener indicadores recientes (últimos 10 segundos)
            threshold = timezone.now() - timedelta(seconds=10)
            indicators = TypingIndicator.objects.filter(
                conversation=conversation,
                started_at__gte=threshold
            ).exclude(
                user=request.user  # Excluir al propio usuario
            )

            serializer = self.get_serializer(indicators, many=True)
            return Response(serializer.data)

        except Conversation.DoesNotExist:
            return Response(
                {'error': 'Conversación no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )
