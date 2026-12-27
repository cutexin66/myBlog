from django import template

register = template.Library()

@register.filter(name='tag_name')
def tag_name(tag):
    """
    自定义标签过滤器，确保只返回标签名称
    """
    if hasattr(tag, 'name'):
        return tag.name
    return str(tag)
