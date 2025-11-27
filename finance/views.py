from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from userapp.decorators import role_required
from django.utils import timezone
from datetime import date
from decimal import Decimal
from django.db import models
import json

from finance.models import Budget, BudgetRequest, Expense
from userapp.models import Department

def _last_n_months(n=6):
    today = date.today().replace(day=1)
    months = []
    for i in range(n):
        y = today.year
        m = today.month - i
        while m <= 0:
            y -= 1
            m += 12
        months.append(date(y, m, 1))
    return list(reversed(months))

@login_required
@role_required(['admin'])
def admin_dashboard(request):
    current_month = date.today().replace(day=1)
    current_key = current_month.strftime('%Y-%m')
    departments = Department.objects.all()

    base_total = Budget.objects.filter(budget_type='monthly', month=current_key)\
                   .aggregate(total=models.Sum('amount'))['total'] or Decimal('0')
    inc_total = Budget.objects.filter(budget_type='increment', month=current_key)\
                  .aggregate(total=models.Sum('amount'))['total'] or Decimal('0')
    total_assigned_budget = base_total + inc_total

    total_expenses_month = Expense.objects.filter(
        expense_date__year=current_month.year,
        expense_date__month=current_month.month
    ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0')

    remaining_budget = total_assigned_budget - total_expenses_month
    pending_requests = BudgetRequest.objects.filter(status='pending').count()

    pie_labels = []
    pie_values = []
    for dept in departments:
        val = Expense.objects.filter(
            component__department=dept,
            expense_date__year=current_month.year,
            expense_date__month=current_month.month
        ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0')
        if val > 0:
            pie_labels.append(dept.name)
            pie_values.append(float(val))

    months_list = _last_n_months(6)
    line_labels = [d.strftime('%Y-%m') for d in months_list]
    line_datasets = []
    for dept in departments:
        data = []
        any_val = False
        for d in months_list:
            v = Expense.objects.filter(
                component__department=dept,
                expense_date__year=d.year,
                expense_date__month=d.month
            ).aggregate(total=models.Sum('amount'))['total'] or Decimal('0')
            fv = float(v)
            data.append(fv)
            if fv > 0:
                any_val = True
        if any_val:
            line_datasets.append({'label': dept.name, 'data': data, 'tension': 0.3})

    bar_labels = line_labels
    bar_budget = []
    bar_expenses = []
    for d in months_list:
        key = d.strftime('%Y-%m')
        b_base = Budget.objects.filter(budget_type='monthly', month=key)\
                 .aggregate(total=models.Sum('amount'))['total'] or Decimal('0')
        b_inc = Budget.objects.filter(budget_type='increment', month=key)\
                .aggregate(total=models.Sum('amount'))['total'] or Decimal('0')
        assigned = b_base + b_inc
        exp = Expense.objects.filter(expense_date__year=d.year, expense_date__month=d.month)\
              .aggregate(total=models.Sum('amount'))['total'] or Decimal('0')
        bar_budget.append(float(assigned))
        bar_expenses.append(float(exp))

    ctx = {
        'total_assigned_budget': total_assigned_budget,
        'total_expenses_month': total_expenses_month,
        'remaining_budget': remaining_budget,
        'pending_requests': pending_requests,
        'pie_labels_json': json.dumps(pie_labels),
        'pie_values_json': json.dumps(pie_values),
        'line_labels_json': json.dumps(line_labels),
        'line_datasets_json': json.dumps(line_datasets),
        'bar_labels_json': json.dumps(bar_labels),
        'bar_budget_json': json.dumps(bar_budget),
        'bar_expenses_json': json.dumps(bar_expenses),
    }
    return render(request, 'admin_dashboard.html', ctx)
