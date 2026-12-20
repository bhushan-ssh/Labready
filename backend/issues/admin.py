from django.contrib import admin

from .models import Issue, IssueUpdate


class IssueUpdateInline(admin.TabularInline):
    model = IssueUpdate
    extra = 0
    can_delete = False
    readonly_fields = ("old_status", "new_status", "changed_by", "note", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    """Read-only: edits here would skip the repair rules and the history."""

    list_display = ("computer", "category", "status", "assigned_to", "created_at")
    list_filter = ("status", "category", "computer__lab")
    inlines = [IssueUpdateInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
