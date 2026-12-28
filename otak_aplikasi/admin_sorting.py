import json

from django.db import transaction
from django.http import JsonResponse
from django.urls import path, reverse


class SortableAdminMixin:
    change_list_template = "admin/sortable_change_list.html"
    list_per_page = 1000

    def get_urls(self):
        opts = self.model._meta
        reorder_url = path(
            "reorder/",
            self.admin_site.admin_view(self.reorder_view),
            name=f"{opts.app_label}_{opts.model_name}_reorder",
        )
        return [reorder_url] + super().get_urls()

    def changelist_view(self, request, extra_context=None):
        opts = self.model._meta
        extra_context = dict(extra_context or {})
        extra_context["sortable_reorder_url"] = reverse(
            f"admin:{opts.app_label}_{opts.model_name}_reorder",
            current_app=self.admin_site.name,
        )
        extra_context["sortable_enabled"] = not request.GET
        return super().changelist_view(request, extra_context=extra_context)

    def reorder_view(self, request):
        if request.method != "POST":
            return JsonResponse(
                {"ok": False, "error": "Method not allowed."},
                status=405,
                headers={"Allow": "POST"},
            )
        if not self.has_change_permission(request):
            return JsonResponse(
                {"ok": False, "error": "Forbidden."}, status=403
            )
        try:
            payload = json.loads(request.body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse(
                {"ok": False, "error": "Invalid JSON."}, status=400
            )
        if not isinstance(payload, dict):
            return JsonResponse(
                {"ok": False, "error": "Invalid payload."}, status=400
            )
        ids = payload.get("ids")
        if not isinstance(ids, list) or not all(
            isinstance(item, int) and not isinstance(item, bool) for item in ids
        ):
            return JsonResponse(
                {"ok": False, "error": "Invalid ID list."}, status=400
            )
        if len(set(ids)) != len(ids):
            return JsonResponse(
                {"ok": False, "error": "Duplicate IDs."}, status=400
            )

        with transaction.atomic():
            objects = list(self.get_queryset(request).select_for_update())
            object_ids = {obj.pk for obj in objects}
            if len(ids) != len(objects) or set(ids) != object_ids:
                return JsonResponse(
                    {"ok": False, "error": "Invalid ID list."}, status=400
                )
            objects_by_id = {obj.pk: obj for obj in objects}
            for index, pk in enumerate(ids):
                obj = objects_by_id[pk]
                obj.urutan = index
                obj.save(update_fields=["urutan"])

        return JsonResponse({"ok": True})
