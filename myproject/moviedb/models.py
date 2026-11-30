from django.core.validators import MaxLengthValidator
from django.db import models
from django.db.models import Q


class Director(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    class Meta:
        ordering = ['last_name', 'first_name']
        indexes = [models.Index(fields=['last_name', 'first_name'])]


class Genre(models.Model):
    name = models.CharField(max_length=100, db_index=True)
    def __str__(self):
        return f"{self.name}"

    class Meta:
        ordering = ['name']


class MovieQuerySet(models.QuerySet):
    def by_genre(self, genre_name):
        return self.filter(genres__name__iexact=genre_name).distinct()

    def search(self, text):
        return self.filter(
            Q(title__icontains=text)
            | Q(description__icontains=text)
            | Q(directors__first_name__icontains=text)
            | Q(directors__last_name__icontains=text)
            | Q(genres__name__icontains=text)
        ).distinct()


class Movie(models.Model):
    title = models.CharField(max_length=200, db_index=True)
    pub_date = models.DateField('year published')
    directors = models.ManyToManyField(Director)
    genres = models.ManyToManyField(Genre)
    description = models.TextField(validators=[MaxLengthValidator(2000)])

    objects = MovieQuerySet.as_manager()

    def __str__(self):
        return f"{self.title} ({self.pub_date.year})"

    class Meta:
        ordering = ['title']
        indexes = [models.Index(fields=['-pub_date', 'title'])]