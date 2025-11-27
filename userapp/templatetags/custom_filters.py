from django import template

register = template.Library()

@register.filter
def sum_amount(components):
    """Calculate total amount of components"""
    return sum(c.amount for c in components)