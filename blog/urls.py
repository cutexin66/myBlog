from django.urls import path, re_path
from . import views

app_name = 'blog'

urlpatterns = [
    path('', views.post_list, name='post_list'),
    path('post/<int:pk>/', views.post_detail, name='post_detail'),
    path('post/new/', views.post_new, name='post_new'),
    path('post/<int:pk>/edit/', views.post_edit, name='post_edit'),
    path('post/<int:pk>/delete/', views.post_delete, name='post_delete'),
    path('post/<int:pk>/publish/', views.post_publish, name='post_publish'),
    path('post/<int:pk>/comment/', views.add_comment_to_post, name='add_comment_to_post'),
    path('post/<int:pk>/like/', views.post_like, name='post_like'),
    path('comment/<int:pk>/delete/', views.delete_comment, name='delete_comment'),
    path('upload_image/', views.upload_image, name='upload_image'),
    path('archive/', views.post_archive, name='post_archive'),
    re_path(r'^tag/(?P<tag_slug>[-\w\u4e00-\u9fff]+)/$', views.post_list_by_tag, name='post_list_by_tag'),
    path('search/', views.post_search, name='post_search'),
    path('tags/edit/', views.edit_tags, name='edit_tags'),
]
