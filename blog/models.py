from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from taggit.managers import TaggableManager
from taggit.models import TagBase, GenericTaggedItemBase
from django.db.models.signals import m2m_changed
from django.dispatch import receiver
from django.utils.text import slugify
import re


class CustomTag(TagBase):
    """自定义Tag模型，支持中文"""
    
    def save(self, *args, **kwargs):
        # 如果slug为空，则使用name作为slug
        if not self.slug:
            # 对于中文，直接使用name作为slug，因为我们的URL模式支持中文
            self.slug = self.name
        super().save(*args, **kwargs)
    
    class Meta:
        verbose_name = "标签"
        verbose_name_plural = "标签"


class TaggedPost(GenericTaggedItemBase):
    """自定义TaggedItem模型"""
    tag = models.ForeignKey(CustomTag, related_name="tagged_posts", on_delete=models.CASCADE)
    
    class Meta:
        verbose_name = "文章标签"
        verbose_name_plural = "文章标签"


class Post(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blog_posts')
    created_date = models.DateTimeField(default=timezone.now)
    published_date = models.DateTimeField(blank=True, null=True)
    tags = TaggableManager(through=TaggedPost)
    
    def publish(self):
        self.published_date = timezone.now()
        self.save()
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('post_detail', kwargs={'pk': self.pk})
    
    @property
    def comments_list(self):
        return self.comments.all().order_by('-created_date')
    
    @property
    def likes_count(self):
        return self.likes.count()


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_date = models.DateTimeField(default=timezone.now)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    is_reply = models.BooleanField(default=False)
    
    def __str__(self):
        return f'Comment by {self.author.username} on {self.post.title}'
    
    def get_absolute_url(self):
        return reverse('post_detail', kwargs={'pk': self.post.pk})
    
    @property
    def has_replies(self):
        return self.replies.exists()


class Like(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    created_date = models.DateTimeField(default=timezone.now)
    
    class Meta:
        unique_together = ('post', 'user')
    
    def __str__(self):
        return f'{self.user.username} likes {self.post.title}'


# 信号处理器：当标签不再被任何文章使用时自动删除
@receiver(m2m_changed, sender=Post.tags.through)
def auto_delete_unused_tags(sender, instance, action, reverse, model, pk_set, **kwargs):
    if action == "post_remove" or action == "post_clear":
        # 获取所有自定义标签
        all_tags = CustomTag.objects.all()
        
        # 检查每个标签是否被任何文章使用
        for tag in all_tags:
            if not Post.objects.filter(tags=tag).exists():
                # 如果标签没有被任何文章使用，则删除
                tag.delete()
