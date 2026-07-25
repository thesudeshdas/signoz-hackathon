from django.core.management.base import BaseCommand

from demo.models import Product, ScenarioState
from demo.services import SCENARIOS, reset_demo_data


class Command(BaseCommand):
    help = "Seed Pulse Market when the demo database is empty."

    def handle(self, *args, **options):
        if not Product.objects.exists():
            reset_demo_data()
            self.stdout.write(self.style.SUCCESS("Pulse Market demo data was seeded."))
            return

        for scenario_id, (title, signal) in SCENARIOS.items():
            ScenarioState.objects.get_or_create(
                scenario_id=scenario_id,
                defaults={"title": title, "signal": signal},
            )
        self.stdout.write("Pulse Market seed data already exists.")
