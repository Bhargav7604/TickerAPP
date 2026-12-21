from django.core.management.base import BaseCommand

from frontend.public_pages import landing_seo


class Command(BaseCommand):
    help = "Write the landing page's search-engine block (title, meta, JSON-LD, readable copy) into public/index.html."

    def handle(self, *args, **options):
        landing_seo.write()
        self.stdout.write("public/index.html updated.")
