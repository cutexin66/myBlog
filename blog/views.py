from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.contrib.postgres.search import SearchVector, SearchQuery, SearchRank
from .models import Post, Comment, Like, CustomTag
from .forms import PostForm, CommentForm, ReplyForm, TagEditForm
from django import forms
import os
import uuid
from django.conf import settings


def post_list(request):
    posts = Post.objects.filter(published_date__lte=timezone.now()).order_by('-published_date')
    paginator = Paginator(posts, 5)  # Show 5 posts per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'posts': page_obj,
        'page_obj': page_obj,
    }
    return render(request, 'blog/post_list.html', context)


def post_detail(request, pk):
    post = get_object_or_404(Post, pk=pk)
    
    # 获取所有评论，并按创建日期排序
    comments = post.comments.all().order_by('created_date')
    new_comment = None
    
    # Check if user has liked this post
    user_liked = False
    if request.user.is_authenticated:
        user_liked = Like.objects.filter(post=post, user=request.user).exists()
    
    # 如果是POST请求，表示用户提交了评论
    if request.method == "POST":
        parent_id = request.POST.get('parent_id', None)
        
        if parent_id:
            # 回复评论
            parent_comment = get_object_or_404(Comment, pk=parent_id)
            form = ReplyForm(request.POST)
        else:
            # 新评论
            form = CommentForm(request.POST)
            
        if form.is_valid():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.post = post
            
            if parent_id:
                comment.parent = parent_comment
                comment.is_reply = True
            
            comment.save()
            # 重定向到同一页面，显示新评论
            return redirect('blog:post_detail', pk=post.pk)
    else:
        form = CommentForm()
    
    # 构建评论树结构
    comment_tree = {}
    for comment in comments:
        if comment.parent is None:
            # 顶级评论
            comment_tree[comment.id] = {
                'comment': comment,
                'replies': []
            }
    
    # 将回复添加到对应的父评论下
    for comment in comments:
        if comment.parent is not None:
            if comment.parent.id in comment_tree:
                comment_tree[comment.parent.id]['replies'].append(comment)
    
    # 对每个评论的回复进行排序
    for comment_id in comment_tree:
        comment_tree[comment_id]['replies'].sort(key=lambda x: x.created_date)
    
    context = {
        'post': post,
        'comments': comments,
        'comment_tree': comment_tree,
        'new_comment': new_comment,
        'comment_form': form,
        'user_liked': user_liked,
        'likes_count': post.likes_count,
    }
    return render(request, 'blog/post_detail.html', context)


@login_required
def post_new(request):
    # 检查用户是否为管理员
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to create posts.')
        return redirect('blog:post_list')
        
    if request.method == "POST":
        form = PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.published_date = timezone.now()
            post.save()
            form.save_m2m()  # 保存多对多关系，如标签
            return redirect('blog:post_detail', pk=post.pk)
    else:
        form = PostForm()
    return render(request, 'blog/post_edit.html', {'form': form, 'post': None})


@login_required
def post_edit(request, pk):
    # 检查用户是否为管理员
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to edit posts.')
        return redirect('blog:post_list')
        
    post = get_object_or_404(Post, pk=pk, author=request.user)
    if request.method == "POST":
        form = PostForm(request.POST, instance=post)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            # 保持原有的发布日期，除非用户点击发布按钮
            if not post.published_date:
                post.published_date = timezone.now()
            post.save()
            form.save_m2m()  # 保存多对多关系，如标签
            return redirect('blog:post_detail', pk=post.pk)
    else:
        form = PostForm(instance=post)
    return render(request, 'blog/post_edit.html', {'form': form, 'post': post})


@login_required
def post_publish(request, pk):
    # 检查用户是否为管理员
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to publish posts.')
        return redirect('blog:post_list')
        
    post = get_object_or_404(Post, pk=pk, author=request.user)
    post.publish()
    return redirect('blog:post_detail', pk=pk)


@login_required
def add_comment_to_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    parent_id = request.POST.get('parent_id', None)
    
    if request.method == "POST":
        if parent_id:
            # 回复评论
            parent_comment = get_object_or_404(Comment, pk=parent_id)
            form = ReplyForm(request.POST)
        else:
            # 新评论
            form = CommentForm(request.POST)
            
        if form.is_valid():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.post = post
            
            if parent_id:
                comment.parent = parent_comment
                comment.is_reply = True
            
            comment.save()
            return redirect('blog:post_detail', pk=post.pk)
    else:
        if parent_id:
            form = ReplyForm()
        else:
            form = CommentForm()
            
    return render(request, 'blog/add_comment_to_post.html', {'form': form})


@login_required
@require_POST
def post_like(request, pk):
    post = get_object_or_404(Post, pk=pk)
    like, created = Like.objects.get_or_create(post=post, user=request.user)
    
    if not created:
        like.delete()
        liked = False
    else:
        liked = True
    
    return JsonResponse({
        'liked': liked,
        'likes_count': post.likes_count
    })


def post_list_by_tag(request, tag_slug):
    tag = get_object_or_404(CustomTag, slug=tag_slug)
    posts = Post.objects.filter(tags__in=[tag], published_date__lte=timezone.now()).order_by('-published_date')
    paginator = Paginator(posts, 5)  # 每页显示5篇文章
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # 获取所有标签
    all_tags = CustomTag.objects.all()
    
    context = {
        'tag': tag,
        'posts': page_obj,
        'page_obj': page_obj,
        'all_tags': all_tags,
    }
    return render(request, 'blog/post_list_by_tag.html', context)


def post_archive(request):
    # 获取按月归档的文章
    posts_by_month = Post.objects.filter(published_date__lte=timezone.now()) \
        .annotate(month=TruncMonth('published_date')) \
        .values('month') \
        .annotate(count=Count('id')) \
        .order_by('-month')
    
    # 获取所有已发布的文章
    posts = Post.objects.filter(published_date__lte=timezone.now()).order_by('-published_date')
    paginator = Paginator(posts, 5)  # 每页显示5篇文章
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # 获取所有标签
    all_tags = CustomTag.objects.all().order_by('name')
    
    context = {
        'posts_by_month': posts_by_month,
        'posts': page_obj,
        'page_obj': page_obj,
        'all_tags': all_tags,
    }
    return render(request, 'blog/post_archive.html', context)


def post_search(request):
    query = request.GET.get('q')
    results = []
    
    if query:
        # 使用普通的数据库查询，不依赖PostgreSQL
        # 添加对作者名的搜索支持
        results = Post.objects.filter(
            Q(title__icontains=query) | 
            Q(content__icontains=query) | 
            Q(tags__name__icontains=query) |
            Q(author__username__icontains=query)
        ).filter(published_date__lte=timezone.now()).distinct().order_by('-published_date')
    
    paginator = Paginator(results, 5)  # 每页显示5篇文章
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'query': query,
        'results': page_obj,
        'page_obj': page_obj,
    }
    return render(request, 'blog/post_search.html', context)


@login_required
def post_delete(request, pk):
    # 检查用户是否为管理员
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to delete posts.')
        return redirect('blog:post_list')
        
    post = get_object_or_404(Post, pk=pk)
    
    if request.method == "POST":
        # 获取文章的所有标签
        post_tags = list(post.tags.all())
        
        # 删除文章
        post.delete()
        
        # 检查每个标签是否还被其他文章使用
        for tag in post_tags:
            if not Post.objects.filter(tags=tag).exists():
                # 如果标签没有被任何文章使用，则删除标签
                tag.delete()
        
        messages.success(request, '文章已成功删除。')
        return redirect('blog:post_list')
    
    # 如果是GET请求，显示确认页面
    context = {
        'post': post,
    }
    return render(request, 'blog/post_confirm_delete.html', context)


@login_required
def edit_tags(request):
    # 检查用户是否为管理员
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to edit tags.')
        return redirect('blog:post_archive')
    
    if request.method == "POST":
        # 获取所有现有的标签
        existing_tags = CustomTag.objects.all()
        
        # 处理标签名称修改
        for tag in existing_tags:
            new_name = request.POST.get(f'tag_name_{tag.id}')
            if new_name and new_name != tag.name:
                # 检查新名称是否已存在
                if not CustomTag.objects.filter(name=new_name).exists():
                    # 更新标签名称
                    tag.name = new_name
                    tag.save()
                else:
                    messages.warning(request, f'标签 "{new_name}" 已存在，无法使用。')
        
        # 处理标签删除
        tags_to_delete = []
        for tag in existing_tags:
            # 检查输入框是否为空，表示要删除标签
            if not request.POST.get(f'tag_name_{tag.id}'):
                tags_to_delete.append(tag)
        
        # 批量删除标签
        for tag in tags_to_delete:
            # 直接删除标签，不检查是否被使用
            # 因为我们的信号处理器会自动处理未被使用的标签
            try:
                tag.delete()
                messages.success(request, f'标签 "{tag.name}" 已成功删除。')
            except Exception as e:
                messages.error(request, f'删除标签 "{tag.name}" 时出错: {str(e)}')
        
        messages.success(request, '标签已成功更新。')
        return redirect('blog:post_archive')
    
    # 获取所有标签
    all_tags = CustomTag.objects.all().order_by('name')
    
    context = {
        'all_tags': all_tags,
    }
    return render(request, 'blog/edit_tags.html', context)


@login_required
@require_POST
def delete_comment(request, pk):
    # 检查用户是否为管理员
    if not request.user.is_staff:
        return JsonResponse({'error': 'You do not have permission to delete comments.'}, status=403)
    
    comment = get_object_or_404(Comment, pk=pk)
    
    # 删除评论
    comment.delete()
    
    return JsonResponse({'success': True, 'message': '评论已成功删除。'})


@login_required
@csrf_exempt
def upload_image(request):
    """处理图片上传"""
    # 检查用户是否为管理员
    if not request.user.is_staff:
        return JsonResponse({
            'success': 0,
            'message': '您没有权限上传图片'
        }, status=403)
    
    if request.method == 'POST':
        # 获取上传的文件
        file = request.FILES.get('editormd-image-file')
        
        # 添加调试信息
        print(f"DEBUG: 收到上传请求，文件: {file}")
        print(f"DEBUG: 所有FILES: {request.FILES}")
        print(f"DEBUG: 所有POST数据: {request.POST}")
        
        if file:
            # 生成唯一的文件名
            file_extension = os.path.splitext(file.name)[1]
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            
            # 创建上传目录（如果不存在）
            upload_dir = os.path.join(settings.MEDIA_ROOT, 'blog_images')
            os.makedirs(upload_dir, exist_ok=True)
            
            # 保存文件
            file_path = os.path.join(upload_dir, unique_filename)
            try:
                with open(file_path, 'wb') as destination:
                    for chunk in file.chunks():
                        destination.write(chunk)
                print(f"DEBUG: 文件保存成功: {file_path}")
            except Exception as e:
                print(f"DEBUG: 文件保存失败: {e}")
                return JsonResponse({
                    'success': 0,
                    'message': f'文件保存失败: {str(e)}'
                })
            
            # 构建图片URL - 确保使用正确的URL格式
            image_url = f"{settings.MEDIA_URL}blog_images/{unique_filename}"
            print(f"DEBUG: 生成的图片URL: {image_url}")
            
            # 返回Editor.md格式的响应
            response_data = {
                'success': 1,
                'message': '图片上传成功',
                'url': image_url
            }
            print(f"DEBUG: 返回响应: {response_data}")
            return JsonResponse(response_data)
        else:
            print("DEBUG: 没有找到上传的文件")
            return JsonResponse({
                'success': 0,
                'message': '没有上传文件'
            })
    else:
        print(f"DEBUG: 非法请求方法: {request.method}")
        return JsonResponse({
            'success': 0,
            'message': '非法请求'
        })
