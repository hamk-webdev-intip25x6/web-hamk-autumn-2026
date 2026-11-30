"""Populate the moviedb tables with 20 popular films.

Run from the project root (the folder containing manage.py):
    python moviedb/populate_db.py

Movies that already exist (same title and year) are skipped, so the script
can be run repeatedly without creating duplicates.
"""
import os
import sys
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myproject.settings')

import django

django.setup()

from moviedb.models import Director, Genre, Movie  # noqa: E402

# (title, year, directors as (first, last), genres, description)
MOVIES = [
    ('The Shawshank Redemption', 1994, [('Frank', 'Darabont')], ['drama'],
     'Two imprisoned men bond over years in Shawshank State Penitentiary, finding solace and redemption.'),
    ('The Godfather', 1972, [('Francis Ford', 'Coppola')], ['crime', 'drama'],
     'The aging patriarch of an organized crime dynasty transfers control of his empire to his reluctant son.'),
    ('The Dark Knight', 2008, [('Christopher', 'Nolan')], ['action', 'crime', 'drama'],
     'Batman faces the Joker, a criminal mastermind who plunges Gotham City into chaos.'),
    ('Pulp Fiction', 1994, [('Quentin', 'Tarantino')], ['crime', 'drama'],
     'The lives of hitmen, a boxer, and gangsters intertwine in several interconnected Los Angeles stories.'),
    ('Forrest Gump', 1994, [('Robert', 'Zemeckis')], ['drama', 'romance'],
     'A kind-hearted man from Alabama unwittingly influences several defining events of American history.'),
    ('Inception', 2010, [('Christopher', 'Nolan')], ['action', 'sci-fi', 'thriller'],
     'A thief who steals secrets through dreams is offered a chance to erase his criminal past by planting an idea.'),
    ('The Matrix', 1999, [('Lana', 'Wachowski'), ('Lilly', 'Wachowski')], ['action', 'sci-fi'],
     'A hacker learns that reality is a simulation controlled by machines and joins a rebellion against them.'),
    ('Fight Club', 1999, [('David', 'Fincher')], ['drama', 'thriller'],
     'An insomniac office worker forms an underground fight club with a soap salesman.'),
    ('Goodfellas', 1990, [('Martin', 'Scorsese')], ['crime', 'drama'],
     'The rise and fall of Henry Hill, a half-Irish, half-Sicilian mobster, over three decades.'),
    ('The Lord of the Rings: The Fellowship of the Ring', 2001, [('Peter', 'Jackson')], ['fantasy', 'adventure'],
     'A hobbit and eight companions set out to destroy the One Ring before the Dark Lord can reclaim it.'),
    ('Star Wars: Episode IV - A New Hope', 1977, [('George', 'Lucas')], ['sci-fi', 'adventure', 'action'],
     'A farm boy joins a rebel princess, a smuggler, and two droids to rescue her from an evil Empire.'),
    ('Jurassic Park', 1993, [('Steven', 'Spielberg')], ['sci-fi', 'adventure'],
     'A theme park of cloned dinosaurs turns deadly when the creatures escape containment.'),
    ('Titanic', 1997, [('James', 'Cameron')], ['drama', 'romance'],
     'A young couple from different social classes fall in love aboard the ill-fated RMS Titanic.'),
    ('Avatar', 2009, [('James', 'Cameron')], ['sci-fi', 'action', 'adventure'],
     'A paraplegic Marine is sent to the moon Pandora and becomes torn between two worlds.'),
    ('The Lion King', 1994, [('Roger', 'Allers'), ('Rob', 'Minkoff')], ['animation', 'family', 'drama'],
     'A lion cub flees his kingdom after his father is killed, and must return to claim his place as king.'),
    ('Parasite', 2019, [('Bong', 'Joon-ho')], ['thriller', 'drama'],
     'A poor family schemes to become employed by a wealthy household, with unexpected consequences.'),
    ('Gladiator', 2000, [('Ridley', 'Scott')], ['action', 'drama'],
     'A betrayed Roman general is forced into slavery and rises as a gladiator seeking revenge.'),
    ("Schindler's List", 1993, [('Steven', 'Spielberg')], ['drama', 'history'],
     'A German businessman saves the lives of more than a thousand Jewish refugees during the Holocaust.'),
    ('Interstellar', 2014, [('Christopher', 'Nolan')], ['sci-fi', 'drama', 'adventure'],
     'A team of explorers travels through a wormhole in space to find a new home for humanity.'),
    ('The Silence of the Lambs', 1991, [('Jonathan', 'Demme')], ['thriller', 'crime', 'horror'],
     'An FBI trainee seeks the help of an imprisoned cannibal to catch another serial killer.'),
]


def populate():
    added = 0
    for title, year, directors, genre_names, description in MOVIES:
        if Movie.objects.filter(title=title, pub_date__year=year).exists():
            continue

        movie = Movie.objects.create(
            title=title,
            pub_date=date(year, 1, 1),
            description=description,
        )
        for first_name, last_name in directors:
            director, _ = Director.objects.get_or_create(
                first_name=first_name, last_name=last_name
            )
            movie.directors.add(director)
        for name in genre_names:
            genre, _ = Genre.objects.get_or_create(name=name.lower())
            movie.genres.add(genre)
        added += 1

    print(f'Added {added} movie(s). {len(MOVIES) - added} already existed.')


if __name__ == '__main__':
    populate()
