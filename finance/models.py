from django.db import models
from userapp.models import Department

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
