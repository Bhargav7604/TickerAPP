from pathlib import Path

from django.core.management.base import BaseCommand
from django.test.utils import setup_test_environment

from frontend.public_pages.score import markdown, scorecard


class Command(BaseCommand):
    help = "Score every public page out of 10 for SEO, AEO, GEO, AIO and SXO; writes marketing/seo-scorecard.md."

    def handle(self, *args, **options):
        setup_test_environment()
        text = markdown(scorecard())
        Path("marketing").mkdir(exist_ok=True)
        Path("marketing/seo-scorecard.md").write_text(text, encoding="utf-8")
        self.stdout.write(text)
