from django.core.management.base import BaseCommand

from demo.services import reset_demo_data


class Command(BaseCommand):
    help = "Restore Pulse Market seed data and disarm every demo scenario."

    def handle(self, *args, **options):
        reset_demo_data()
        self.stdout.write(self.style.SUCCESS("Pulse Market demo data was reset."))
