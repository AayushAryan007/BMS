from django import template

register = template.Library()

@register.filter
def sum_amount(components):
    """Calculate total amount of components"""
    return sum(c.amount for c in components)

@register.filter
def sum_budget(budgets):
    """Calculate total budget amount"""
    return sum(b.amount for b in budgets)

@register.filter
def sum_expenses(expenses):
    """Calculate total expenses amount"""
    return sum(e.amount for e in expenses)

@register.filter
def multiply(value, arg):
    """Multiply value by arg"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0