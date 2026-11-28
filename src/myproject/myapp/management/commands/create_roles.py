from django.core.management.base import BaseCommand

from myapp.roles import ensure_roles


class Command(BaseCommand):
    help = "Create or update the Atlas application role groups."

    def handle(self, *args, **options):
        ensure_roles()
        self.stdout.write(self.style.SUCCESS("Atlas roles created or updated."))
