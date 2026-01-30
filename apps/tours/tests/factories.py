"""
Factories para testing del módulo Tours usando Factory Boy.
"""

import factory
from factory.django import DjangoModelFactory
from django.contrib.auth import get_user_model
from datetime import date, timedelta
from apps.tours.models import Tour, TourMember

User = get_user_model()


class UserFactory(DjangoModelFactory):
    """
    Factory para crear usuarios de prueba.
    """

    class Meta:
        model = User

    email = factory.Sequence(lambda n: f'user{n}@giras.test')
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    is_active = True
    is_verified = True


class TourFactory(DjangoModelFactory):
    """
    Factory para crear tours de prueba.
    """

    class Meta:
        model = Tour

    owner = factory.SubFactory(UserFactory)
    name = factory.Faker('catch_phrase')
    artist_name = factory.Faker('name')
    description = factory.Faker('text', max_nb_chars=200)
    genre = factory.Iterator(['rock', 'pop', 'jazz', 'electronic', 'hip-hop'])
    start_date = factory.LazyFunction(lambda: date.today() + timedelta(days=30))
    end_date = factory.LazyAttribute(lambda obj: obj.start_date + timedelta(days=90))
    status = 'draft'
    budget = factory.Faker('pydecimal', left_digits=6, right_digits=2, positive=True)
    currency = 'EUR'
    team_size = factory.Faker('random_int', min=5, max=50)
    enable_notifications = True


class TourMemberFactory(DjangoModelFactory):
    """
    Factory para crear miembros de tour de prueba.
    """

    class Meta:
        model = TourMember

    tour = factory.SubFactory(TourFactory)
    user = factory.SubFactory(UserFactory)
    role = 'member'
    position = factory.Faker('job')
    is_active = True


# Factories especializadas

class ActiveTourFactory(TourFactory):
    """
    Factory para tours activos.
    """

    status = 'active'
    start_date = factory.LazyFunction(lambda: date.today() - timedelta(days=10))
    end_date = factory.LazyFunction(lambda: date.today() + timedelta(days=20))


class CompletedTourFactory(TourFactory):
    """
    Factory para tours completados.
    """

    status = 'completed'
    start_date = factory.LazyFunction(lambda: date.today() - timedelta(days=60))
    end_date = factory.LazyFunction(lambda: date.today() - timedelta(days=10))


class TourWithSpotifyFactory(TourFactory):
    """
    Factory para tours con integración Spotify.
    """

    spotify_artist_id = factory.Faker('uuid4')
    spotify_artist_url = factory.LazyAttribute(
        lambda obj: f'https://open.spotify.com/artist/{obj.spotify_artist_id}'
    )
    spotify_image_url = factory.Faker('image_url')
    spotify_followers = factory.Faker('random_int', min=1000, max=1000000)


class TourManagerMemberFactory(TourMemberFactory):
    """
    Factory para tour managers.
    """

    role = 'tour_manager'
    position = 'Tour Manager'


class AdminMemberFactory(TourMemberFactory):
    """
    Factory para admins.
    """

    role = 'admin'
    position = 'Administrator'
