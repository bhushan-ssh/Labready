from django.conf import settings
from django.http import Http404, HttpResponse


def frontend(request):
    """Send the built React app, which then shows the right page for the URL."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.is_file():
        raise Http404("The frontend is not built. Run npm run build, or use npm run dev.")
    response = HttpResponse(index.read_bytes(), content_type="text/html; charset=utf-8")
    response["Cache-Control"] = "no-cache"  # Always pick up the latest version.
    return response
