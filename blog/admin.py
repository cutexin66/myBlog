from django.contrib import admin
from .models import Post, Comment, Like


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'published_date')
    list_filter = ('published_date', 'author')
    search_fields = ('title', 'content')
    date_hierarchy = 'published_date'
    ordering = ('published_date',)
    list_per_page = 20
    
    fieldsets = (
        (None, {
            'fields': ('title', 'content', 'author')
        }),
        ('Publication', {
            'fields': ('published_date',)
        }),
    )


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('author', 'post', 'created_date')
    list_filter = ('created_date', 'post__author')
    search_fields = ('author__username', 'post__title', 'content')
    date_hierarchy = 'created_date'
    ordering = ('-created_date',)
    list_per_page = 20


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ('user', 'post', 'created_date')
    list_filter = ('created_date', 'post__author')
    search_fields = ('user__username', 'post__title')
    date_hierarchy = 'created_date'
    ordering = ('-created_date',)
    list_per_page = 20
