from django.urls.base import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
from django.views.generic.edit import CreateView
from .models import Post

class PostView(LoginRequiredMixin, CreateView):
    login_url = '/login/'
    model = Post
    template_name = 'guestbook/post.html'
    fields = ['comment']
    success_url = reverse_lazy('guestbook:index')

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)


class IndexView(ListView):
    model = Post
    template_name = 'guestbook/index.html'
    context_object_name = 'posts'
    login_url = '/login/'

    def get_queryset(self):
        return Post.objects.all().order_by('-date')