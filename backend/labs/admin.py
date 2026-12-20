from django.contrib import admin

from .models import Computer, Lab

admin.site.register(Lab)


@admin.register(Computer)
class ComputerAdmin(admin.ModelAdmin):
    list_display = ("label", "lab", "row", "column")
    list_filter = ("lab",)
    search_fields = ("label",)
