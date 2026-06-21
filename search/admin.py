from django.contrib import admin

from search.models import SearchMatch, SearchQuery


class SearchMatchInline(admin.TabularInline):
    model = SearchMatch
    extra = 0
    readonly_fields = ("subject", "score", "rank", "is_above_threshold")
    can_delete = False


@admin.register(SearchQuery)
class SearchQueryAdmin(admin.ModelAdmin):
    list_display = ("id", "agency", "status", "exists", "best_score", "candidate_count", "created_at")
    list_filter = ("agency", "status", "exists")
    search_fields = ("id",)
    readonly_fields = (
        "created_at",
        "updated_at",
        "started_at",
        "completed_at",
        "exists",
        "best_match",
        "best_score",
        "candidate_count",
    )
    raw_id_fields = ("agency", "probe_sample", "best_match")
    inlines = [SearchMatchInline]


@admin.register(SearchMatch)
class SearchMatchAdmin(admin.ModelAdmin):
    list_display = ("id", "query", "subject", "rank", "score", "is_above_threshold")
    list_filter = ("is_above_threshold",)
    raw_id_fields = ("query", "subject")
