from datetime import date

from django.core.exceptions import ValidationError
from django.db import transaction
from django.test import TestCase
from django.urls import reverse

from .models import Director, Genre, Movie


def make_movie(title='Test film', pub_date=date(2000, 1, 1), description='A description.',
               directors=(), genres=()):
    movie = Movie.objects.create(title=title, pub_date=pub_date, description=description)
    for first_name, last_name in directors:
        director, _ = Director.objects.get_or_create(first_name=first_name, last_name=last_name)
        movie.directors.add(director)
    for name in genres:
        genre, _ = Genre.objects.get_or_create(name=name)
        movie.genres.add(genre)
    return movie


class MovieModelTests(TestCase):
    def test_str_includes_title_and_year(self):
        movie = make_movie(title='Inception', pub_date=date(2010, 7, 16))
        self.assertEqual(str(movie), 'Inception (2010)')

    def test_director_and_genre_str(self):
        self.assertEqual(str(Director(first_name='Aki', last_name='Kaurismäki')), 'Aki Kaurismäki')
        self.assertEqual(str(Genre(name='drama')), 'drama')


class UnicodeTests(TestCase):
    """Titles, names, genres and descriptions in several scripts are stored and searchable."""

    CASES = [
        {
            'label': 'english',
            'title': 'The Matrix',
            'description': 'A hacker discovers the truth about reality.',
            'director': ('Lana', 'Wachowski'),
            'genre': 'sci-fi',
        },
        {
            'label': 'finnish',
            'title': 'Tulitikkutehtaan tyttö',
            'description': 'Äitipuoli ja työläistyttö Helsingissä.',
            'director': ('Aki', 'Kaurismäki'),
            'genre': 'draama',
        },
        {
            'label': 'arabic',
            'title': 'الأرض',
            'description': 'قصة فلاح مصري يدافع عن أرضه أمام السلطة.',
            'director': ('يوسف', 'شاهين'),
            'genre': 'دراما',
        },
        {
            'label': 'cyrillic',
            'title': 'Бриллиантовая рука',
            'description': 'Комедия о незадачливом советском служащем.',
            'director': ('Леонид', 'Гайдай'),
            'genre': 'комедия',
        },
        {
            'label': 'simplified_chinese',
            'title': '霸王别姬',
            'description': '两位京剧演员的一生与时代变迁。',
            'director': ('凯歌', '陈'),
            'genre': '剧情',
        },
    ]

    def setUp(self):
        for case in self.CASES:
            make_movie(
                title=case['title'],
                description=case['description'],
                directors=[case['director']],
                genres=[case['genre']],
            )

    def test_round_trip_preserves_text(self):
        for case in self.CASES:
            with self.subTest(language=case['label']):
                movie = Movie.objects.get(title=case['title'])
                self.assertEqual(movie.description, case['description'])
                self.assertEqual(
                    str(movie.directors.get()),
                    f"{case['director'][0]} {case['director'][1]}",
                )
                self.assertEqual(movie.genres.get().name, case['genre'])

    def test_search_finds_title_in_each_language(self):
        for case in self.CASES:
            with self.subTest(language=case['label']):
                results = list(Movie.objects.search(case['title']))
                self.assertEqual([m.title for m in results], [case['title']])

    def test_search_finds_description_in_each_language(self):
        for case in self.CASES:
            with self.subTest(language=case['label']):
                fragment = case['description'][:6]
                titles = [m.title for m in Movie.objects.search(fragment)]
                self.assertIn(case['title'], titles)

    def test_search_finds_director_name_in_each_language(self):
        for case in self.CASES:
            with self.subTest(language=case['label']):
                titles = [m.title for m in Movie.objects.search(case['director'][1])]
                self.assertIn(case['title'], titles)

    def test_by_genre_matches_non_ascii_genre(self):
        for case in self.CASES:
            with self.subTest(language=case['label']):
                titles = [m.title for m in Movie.objects.by_genre(case['genre'])]
                self.assertEqual(titles, [case['title']])

    def test_search_returns_nothing_for_unknown_text(self):
        self.assertEqual(list(Movie.objects.search('ไม่มี')), [])


class ValidationTests(TestCase):
    def valid_movie_kwargs(self, **overrides):
        kwargs = {'title': 'Valid', 'pub_date': date(1999, 5, 5), 'description': 'Text'}
        kwargs.update(overrides)
        return kwargs

    def test_title_at_max_length_is_valid(self):
        Movie(**self.valid_movie_kwargs(title='a' * 200)).full_clean()

    def test_title_over_max_length_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            Movie(**self.valid_movie_kwargs(title='a' * 201)).full_clean()
        self.assertIn('title', ctx.exception.message_dict)

    def test_cyrillic_title_over_max_length_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            Movie(**self.valid_movie_kwargs(title='ж' * 201)).full_clean()
        self.assertIn('title', ctx.exception.message_dict)

    def test_chinese_title_over_max_length_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            Movie(**self.valid_movie_kwargs(title='电' * 201)).full_clean()
        self.assertIn('title', ctx.exception.message_dict)

    def test_description_at_max_length_is_valid(self):
        Movie(**self.valid_movie_kwargs(description='ي' * 2000)).full_clean()

    def test_description_over_max_length_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            Movie(**self.valid_movie_kwargs(description='x' * 2001)).full_clean()
        self.assertIn('description', ctx.exception.message_dict)

    def test_director_name_over_max_length_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            Director(first_name='a' * 101, last_name='Smith').full_clean()
        self.assertIn('first_name', ctx.exception.message_dict)

    def test_genre_name_over_max_length_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            Genre(name='g' * 101).full_clean()
        self.assertIn('name', ctx.exception.message_dict)


class InvalidDateTests(TestCase):
    def test_malformed_date_string_is_rejected_by_full_clean(self):
        for value in ['not-a-date', '31.12.1999', '1999-13-01', '1999-02-30', '']:
            with self.subTest(value=value):
                movie = Movie(title='Bad date', pub_date=value, description='x')
                with self.assertRaises(ValidationError) as ctx:
                    movie.full_clean()
                self.assertIn('pub_date', ctx.exception.message_dict)

    def test_malformed_date_string_cannot_be_saved(self):
        with self.assertRaises(ValidationError):
            with transaction.atomic():
                Movie.objects.create(title='Bad date', pub_date='1999-02-30', description='x')
        self.assertFalse(Movie.objects.exists())

    def test_valid_iso_date_string_is_accepted(self):
        movie = Movie.objects.create(title='Good date', pub_date='1999-12-31', description='x')
        movie.refresh_from_db()
        self.assertEqual(movie.pub_date, date(1999, 12, 31))


class QuerySetOrderingTests(TestCase):
    def setUp(self):
        make_movie(title='Charlie', pub_date=date(1990, 1, 1), genres=['drama'])
        make_movie(title='Alpha', pub_date=date(2005, 1, 1), genres=['action'])
        make_movie(title='Bravo', pub_date=date(2020, 1, 1), genres=['drama', 'thriller'])

    def test_default_order_is_alphabetical_by_title(self):
        self.assertEqual(
            list(Movie.objects.values_list('title', flat=True)),
            ['Alpha', 'Bravo', 'Charlie'],
        )

    def test_reverse_pub_date_order(self):
        self.assertEqual(
            [m.title for m in Movie.objects.order_by('-pub_date')],
            ['Bravo', 'Alpha', 'Charlie'],
        )

    def test_genres_are_alphabetical(self):
        self.assertEqual(
            list(Genre.objects.values_list('name', flat=True)),
            ['action', 'drama', 'thriller'],
        )

    def test_directors_are_sorted_by_last_then_first_name(self):
        make_movie(title='Z', directors=[('Zed', 'Adams'), ('Amy', 'Adams')])
        make_movie(title='Y', directors=[('Bob', 'Brown')])
        self.assertEqual(
            [str(d) for d in Director.objects.all()],
            ['Amy Adams', 'Zed Adams', 'Bob Brown'],
        )


class QuerySetFilterTests(TestCase):
    def test_by_genre_is_case_insensitive(self):
        make_movie(title='Crime film', genres=['crime'])
        self.assertEqual([m.title for m in Movie.objects.by_genre('CRIME')], ['Crime film'])

    def test_by_genre_does_not_return_duplicates(self):
        make_movie(title='Two matching genres', genres=['drama', 'Drama'])
        self.assertEqual(Movie.objects.by_genre('drama').count(), 1)

    def test_search_matches_title_description_director_and_genre(self):
        make_movie(title='Needle in title')
        make_movie(title='Other', description='Contains needle here')
        make_movie(title='Third', directors=[('Needle', 'Person')])
        make_movie(title='Fourth', genres=['needle-genre'])
        make_movie(title='Unrelated')
        self.assertEqual(
            sorted(m.title for m in Movie.objects.search('needle')),
            ['Fourth', 'Needle in title', 'Other', 'Third'],
        )

    def test_search_is_case_insensitive_for_ascii(self):
        make_movie(title='Inception')
        self.assertEqual([m.title for m in Movie.objects.search('inception')], ['Inception'])

    def test_search_returns_each_movie_once_when_several_fields_match(self):
        make_movie(title='Nolan film', directors=[('Christopher', 'Nolan'), ('Jonathan', 'Nolan')])
        self.assertEqual(Movie.objects.search('nolan').count(), 1)


class MovieWebUITestBase(TestCase):
    def setUp(self):
        self.director = Director.objects.create(first_name='Aki', last_name='Kaurismäki')
        self.genre = Genre.objects.create(name='drama')

    def form_data(self, **overrides):
        data = {
            'title': 'New film',
            'pub_date': '1999-05-05',
            'directors': [self.director.pk],
            'genres': [self.genre.pk],
            'description': 'A description.',
        }
        data.update(overrides)
        return data

    def assertFormHasError(self, response, field):
        self.assertEqual(response.status_code, 200)
        self.assertIn(field, response.context['form'].errors)


class CreateMovieViewTests(MovieWebUITestBase):
    url = reverse('moviedb:create')

    def test_get_shows_empty_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Add a New Movie')
        self.assertContains(response, 'name="title"')

    def test_valid_post_creates_movie_and_redirects(self):
        response = self.client.post(self.url, self.form_data())
        self.assertRedirects(response, reverse('moviedb:index'))
        movie = Movie.objects.get(title='New film')
        self.assertEqual(movie.pub_date.isoformat(), '1999-05-05')
        self.assertEqual(list(movie.directors.all()), [self.director])
        self.assertEqual(list(movie.genres.all()), [self.genre])

    def test_valid_post_accepts_multilingual_text(self):
        cases = [
            ('Tulitikkutehtaan tyttö', 'Äitipuoli ja työläistyttö.'),
            ('الأرض', 'قصة فلاح مصري.'),
            ('Бриллиантовая рука', 'Комедия о советском служащем.'),
            ('霸王别姬', '两位京剧演员的一生。'),
        ]
        for title, description in cases:
            with self.subTest(title=title):
                response = self.client.post(
                    self.url, self.form_data(title=title, description=description)
                )
                self.assertRedirects(response, reverse('moviedb:index'))
                self.assertEqual(Movie.objects.get(title=title).description, description)

    def test_missing_title_is_rejected(self):
        response = self.client.post(self.url, self.form_data(title=''))
        self.assertFormHasError(response, 'title')
        self.assertFalse(Movie.objects.exists())

    def test_malformed_date_is_rejected(self):
        for value in ['not-a-date', '31.12.1999', '1999-02-30', '1999-13-01', '']:
            with self.subTest(value=value):
                response = self.client.post(self.url, self.form_data(pub_date=value))
                self.assertFormHasError(response, 'pub_date')
        self.assertFalse(Movie.objects.exists())

    def test_overlong_title_is_rejected(self):
        response = self.client.post(self.url, self.form_data(title='ж' * 201))
        self.assertFormHasError(response, 'title')
        self.assertFalse(Movie.objects.exists())

    def test_overlong_description_is_rejected(self):
        response = self.client.post(self.url, self.form_data(description='x' * 2001))
        self.assertFormHasError(response, 'description')
        self.assertFalse(Movie.objects.exists())

    def test_missing_director_and_genre_are_rejected(self):
        response = self.client.post(self.url, self.form_data(directors=[], genres=[]))
        self.assertFormHasError(response, 'directors')
        self.assertFormHasError(response, 'genres')
        self.assertFalse(Movie.objects.exists())

    def test_nonexistent_director_pk_is_rejected(self):
        response = self.client.post(self.url, self.form_data(directors=[99999]))
        self.assertFormHasError(response, 'directors')
        self.assertFalse(Movie.objects.exists())

    def test_non_numeric_genre_pk_is_rejected(self):
        response = self.client.post(self.url, self.form_data(genres=['abc']))
        self.assertFormHasError(response, 'genres')
        self.assertFalse(Movie.objects.exists())


class UpdateMovieViewTests(MovieWebUITestBase):
    def setUp(self):
        super().setUp()
        self.movie = Movie.objects.create(
            title='Original', pub_date=date(1990, 1, 1), description='Original text'
        )
        self.movie.directors.add(self.director)
        self.movie.genres.add(self.genre)
        self.url = reverse('moviedb:update', args=[self.movie.pk])

    def test_get_prefills_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Update a Movie Information')
        self.assertContains(response, 'value="Original"')

    def test_valid_post_updates_movie_and_redirects(self):
        response = self.client.post(self.url, self.form_data(
            title='Updated Title',
            pub_date='2001-02-03',
            description='Новое описание',
            genres=[Genre.objects.create(name='комедия').pk],
        ))
        self.assertRedirects(response, reverse('moviedb:index'))
        self.movie.refresh_from_db()
        self.assertEqual(self.movie.title, 'Updated Title')
        self.assertEqual(self.movie.pub_date.isoformat(), '2001-02-03')
        self.assertEqual(self.movie.description, 'Новое описание')
        self.assertEqual([g.name for g in self.movie.genres.all()], ['комедия'])

    def test_invalid_post_does_not_change_movie(self):
        cases = [
            ({'title': ''}, 'title'),
            ({'pub_date': 'yesterday'}, 'pub_date'),
            ({'pub_date': '1999-02-30'}, 'pub_date'),
            ({'title': 'T' * 201}, 'title'),
            ({'description': 'x' * 2001}, 'description'),
            ({'directors': [99999]}, 'directors'),
        ]
        for overrides, field in cases:
            with self.subTest(field=field, overrides=overrides):
                response = self.client.post(self.url, self.form_data(**overrides))
                self.assertFormHasError(response, field)
                self.movie.refresh_from_db()
                self.assertEqual(self.movie.title, 'Original')
                self.assertEqual(self.movie.pub_date, date(1990, 1, 1))

    def test_unknown_movie_returns_404(self):
        response = self.client.get(reverse('moviedb:update', args=[99999]))
        self.assertEqual(response.status_code, 404)


class DeleteMovieViewTests(MovieWebUITestBase):
    def setUp(self):
        super().setUp()
        self.movie = Movie.objects.create(
            title='Doomed film', pub_date=date(1990, 1, 1), description='Bye'
        )
        self.movie.directors.add(self.director)
        self.movie.genres.add(self.genre)
        self.url = reverse('moviedb:delete', args=[self.movie.pk])

    def test_get_shows_confirmation_without_deleting(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Doomed film')
        self.assertTrue(Movie.objects.filter(pk=self.movie.pk).exists())

    def test_post_deletes_movie_and_keeps_directors_and_genres(self):
        response = self.client.post(self.url)
        self.assertRedirects(response, reverse('moviedb:index'))
        self.assertFalse(Movie.objects.filter(pk=self.movie.pk).exists())
        self.assertTrue(Director.objects.filter(pk=self.director.pk).exists())
        self.assertTrue(Genre.objects.filter(pk=self.genre.pk).exists())

    def test_deleting_same_movie_twice_returns_404(self):
        self.client.post(self.url)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 404)

    def test_unknown_movie_returns_404(self):
        response = self.client.post(reverse('moviedb:delete', args=[99999]))
        self.assertEqual(response.status_code, 404)


class IndexViewTests(MovieWebUITestBase):
    url = reverse('moviedb:index')

    def test_empty_database_shows_message(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No new movies were available.')

    def test_lists_only_five_latest_movies_newest_first(self):
        for year in range(1990, 1997):
            make_movie(title=f'Film {year}', pub_date=date(year, 1, 1))
        response = self.client.get(self.url)
        titles = [m.title for m in response.context['latest_movies']]
        self.assertEqual(titles, ['Film 1996', 'Film 1995', 'Film 1994', 'Film 1993', 'Film 1992'])
        self.assertNotContains(response, 'Film 1991')

    def test_excludes_future_movies(self):
        make_movie(title='Future film', pub_date=date(2100, 1, 1))
        make_movie(title='Past film', pub_date=date(2000, 1, 1))
        response = self.client.get(self.url)
        self.assertNotContains(response, 'Future film')
        self.assertContains(response, 'Past film')

    def test_shows_directors_genres_and_links(self):
        movie = make_movie(title='Shown film', pub_date=date(2010, 1, 1),
                           directors=[('Aki', 'Kaurismäki')], genres=['drama'])
        response = self.client.get(self.url)
        self.assertContains(response, 'Shown film')
        self.assertContains(response, 'Aki Kaurismäki')
        self.assertContains(response, '<li>drama</li>')
        self.assertContains(response, f'href="{movie.id}/"')
        self.assertContains(response, f'href="{movie.id}/delete/"')

    def test_renders_multilingual_titles(self):
        make_movie(title='霸王别姬', pub_date=date(2000, 1, 1))
        make_movie(title='الأرض', pub_date=date(2001, 1, 1))
        response = self.client.get(self.url)
        self.assertContains(response, '霸王别姬')
        self.assertContains(response, 'الأرض')

    def test_escapes_html_in_user_supplied_title(self):
        make_movie(title='<script>alert(1)</script>', pub_date=date(2000, 1, 1))
        response = self.client.get(self.url)
        self.assertNotContains(response, '<script>alert(1)</script>')
        self.assertContains(response, '&lt;script&gt;alert(1)&lt;/script&gt;')
