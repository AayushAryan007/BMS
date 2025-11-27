from django.db import models
from django.utils import timezone
from django.db.models import Sum
from django.contrib.auth.models import User
from userapp.models import Department
from datetime import date

def current_month():
    return timezone.now().strftime('%Y-%m')

class Budget(models.Model):
    BUDGET_TYPES = (
        ('monthly', 'Monthly Base'),
        ('increment', 'Increment'),
    )
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    budget_type = models.CharField(max_length=20, choices=BUDGET_TYPES)
    month = models.CharField(max_length=7, default=current_month)  # YYYY-MM
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['department', 'month']),
        ]

    def __str__(self):
        return f"{self.department.name} / {self.month} / {self.budget_type} / ₹{self.amount}"

    @staticmethod
    def get_total_budget_for_month(department, month_date):
        ym = month_date.strftime('%Y-%m')
        total = Budget.objects.filter(department=department, month=ym).aggregate(total=Sum('amount'))['total'] or 0
        return total

    @staticmethod
    def get_available_budget(department, month_date):
        total_budget = Budget.get_total_budget_for_month(department, month_date)
        total_expenses = Expense.get_total_expenses_for_month(department, month_date)
        return total_budget - total_expenses


class Component(models.Model):
    name = models.CharField(max_length=255)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='components')
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Total expense amount for this component")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Component'
        verbose_name_plural = 'Components'

    def __str__(self):
        return f"{self.name} - {self.department.name} (₹{self.amount})"


class Expense(models.Model):
    component = models.ForeignKey(Component, on_delete=models.CASCADE, related_name='expenses')
    amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="Expense amount")
    description = models.TextField(help_text="Description of the expense")
    expense_date = models.DateField(help_text="Date of expense")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_expenses')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Expense'
        verbose_name_plural = 'Expenses'

    def __str__(self):
        return f"{self.component.name} - ₹{self.amount} on {self.expense_date}"
    
    @staticmethod
    def get_total_expenses_for_month(department, month_date):
        """Get total expenses for a department in a specific month"""
        expenses = Expense.objects.filter(
            component__department=department,
            expense_date__year=month_date.year,
            expense_date__month=month_date.month
        )
        total = expenses.aggregate(total=Sum('amount'))['total'] or 0
        return total
    
    def clean(self):
        """Validate that there's enough budget before saving expense"""
        if not self.expense_date:
            self.expense_date = date.today()
        
        department = self.component.department
        month_date = self.expense_date.replace(day=1)
        
        available_budget = Budget.get_available_budget(department, month_date)
        
        # If editing existing expense, add back its amount to available budget
        if self.pk:
            old_expense = Expense.objects.get(pk=self.pk)
            available_budget += old_expense.amount
        
        if self.amount > available_budget:
            error_message = (
                f'Insufficient budget. '
                f'Available: Rs.{available_budget:.2f}, '
                f'Required: Rs.{self.amount:.2f}. '
                f'Please request a budget increment.'
            )
            raise ValidationError({'amount': error_message})
    
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        
        # Update component total amount
        total = self.component.expenses.aggregate(total=Sum('amount'))['total'] or 0
        self.component.amount = total
        self.component.save()


class BudgetRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('revised', 'Revised'), 
    ]
    
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='budget_requests')
    requested_amount = models.DecimalField(max_digits=12, decimal_places=2, help_text="Requested budget increment")
    month = models.DateField(help_text="Budget increment for which month")
    reason = models.TextField(help_text="Reason for budget increment request")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    requested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='budget_requests')
    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_requests')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    admin_notes = models.TextField(blank=True, help_text="Admin's notes on the request")

    class Meta:
        ordering = ['-requested_at']
        verbose_name = 'Budget Request'
        verbose_name_plural = 'Budget Requests'

    def __str__(self):
        return f"{self.department.name} - ₹{self.requested_amount} - {self.status}"
