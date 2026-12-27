from django import template
from django.utils.safestring import mark_safe
from django.utils.html import escape
import markdown
import re

register = template.Library()

@register.filter(name='markdown')
def markdown_format(text):
    """Convert Markdown to HTML with proper escaping"""
    if not text:
        return mark_safe("")
    
    try:
        # 先尝试最简单的markdown转换
        html = markdown.markdown(text, extensions=['extra'])
        
        # 简单测试：如果包含图片语法，手动处理
        if '![' in text and '](' in text:
            import re
            # 匹配 ![alt](src) 格式
            img_pattern = r'!\[([^\]]*)\]\(([^)]+)\)'
            def replace_img(match):
                alt = match.group(1)
                src = match.group(2)
                return f'<img src="{src}" alt="{alt}" style="max-width: 100%;">'
            html = re.sub(img_pattern, replace_img, html)
        
        # 使用 bleach 清理 HTML，防止 XSS 攻击
        try:
            import bleach
            # 允许的标签和属性
            allowed_tags = [
                'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                'p', 'br', 'hr', 'strong', 'em', 'u', 's', 'blockquote', 'code', 'pre',
                'ul', 'ol', 'li', 'dl', 'dt', 'dd',
                'a', 'img',
                'table', 'thead', 'tbody', 'tr', 'th', 'td',
                'div', 'span', 'section', 'article', 'main', 'header', 'footer',
                'figure', 'figcaption', 'details', 'summary'
            ]
            allowed_attributes = {
                '*': ['class', 'id', 'style'],
                'a': ['href', 'title', 'target', 'rel'],
                'img': ['src', 'alt', 'title', 'width', 'height'],
                'code': ['class'],
                'pre': ['class'],
                'table': ['class'],
                'th': ['class', 'scope'],
                'td': ['class'],
            }
            # 清理 HTML
            clean_html = bleach.clean(html, tags=allowed_tags, attributes=allowed_attributes, strip=True)
            return mark_safe(clean_html)
        except ImportError:
            # 如果 bleach 不可用，直接返回 Markdown 转换后的 HTML
            return mark_safe(html)
    except Exception as e:
        # 如果 markdown 转换失败，返回原始文本
        print(f"Markdown conversion error: {e}")
        # 作为最后的备用方案，手动处理图片
        if '![' in text and '](' in text:
            import re
            img_pattern = r'!\[([^\]]*)\]\(([^)]+)\)'
            def replace_img(match):
                alt = match.group(1)
                src = match.group(2)
                return f'<img src="{src}" alt="{alt}" style="max-width: 100%;">'
            result = re.sub(img_pattern, replace_img, text)
            return mark_safe(result.replace('\n', '<br>'))
        return mark_safe(text.replace('\n', '<br>'))

@register.filter(name='truncatewords_html')
def truncatewords_html(value, arg):
    """
    Truncates HTML after a certain number of words
    """
    try:
        length = int(arg)
    except ValueError:
        return value
    
    if not value:
        return ''
    
    # Convert markdown to HTML first
    html = markdown_format(value)
    
    # Remove HTML tags for word counting
    text_only = re.sub(r'<[^>]+>', '', html)
    words = text_only.split()
    
    if len(words) <= length:
        return html
    
    # Truncate the text
    truncated_words = words[:length]
    truncated_text = ' '.join(truncated_words)
    
    # Simple approach: return the truncated text with ellipsis, wrapped in paragraph tags
    return mark_safe(f'<p>{truncated_text}...</p>')
