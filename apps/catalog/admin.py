from django.contrib import admin

from .models import Course, Lesson


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 0
    fields = ('lesson_number', 'title', 'duration_minutes', 'price_usd', 'is_published')
    ordering = ('lesson_number',)
    show_change_link = True


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'level', 'sort_order', 'lesson_count', 'is_published')
    list_editable = ('sort_order', 'is_published')
    list_filter = ('level', 'is_published')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [LessonInline]

    @admin.display(description='Lessons')
    def lesson_count(self, obj):
        return obj.lessons.count()


@admin.action(description='Publish selected lessons')
def publish_selected(modeladmin, request, queryset):
    queryset.update(is_published=True)


@admin.action(description='Unpublish selected lessons')
def unpublish_selected(modeladmin, request, queryset):
    queryset.update(is_published=False)


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'course',
        'lesson_number',
        'duration_minutes',
        'price_usd',
        'video_source_badge',
        'is_published',
    )
    list_filter = ('course', 'is_published')
    list_editable = ('price_usd', 'is_published')
    search_fields = ('title', 'slug', 'course__name')
    prepopulated_fields = {'slug': ('title',)}
    actions = [publish_selected, unpublish_selected]
    fieldsets = (
        (
            None,
            {
                'fields': (
                    'course',
                    'lesson_number',
                    'title',
                    'slug',
                    'description',
                    'duration_minutes',
                    'price_usd',
                    'is_published',
                )
            },
        ),
        (
            'Video & Visuals',
            {
                'fields': (
                    'video_file',
                    'video_url',
                    'thumbnail',
                    'chart_seed',
                    'chart_kind',
                )
            },
        ),
    )

    @admin.display(description='Video Source')
    def video_source_badge(self, obj):
        labels = {
            'file': 'Uploaded file',
            'embed': 'Embed URL',
            'direct_url': 'Stream URL',
            'placeholder': 'Placeholder',
        }
        return labels.get(obj.video_source_type, 'Placeholder')
