import sys

from django.apps import AppConfig
from django.conf import settings
from django.db.models.signals import post_migrate


def create_roles(sender, **kwargs):
    from .roles import ensure_roles

    ensure_roles(using=kwargs["using"])


def seed_initial_datasets(sender, **kwargs):
    if not getattr(settings, "ATLAS_AUTO_IMPORT_ON_STARTUP", True) or "test" in sys.argv:
        return

    from .services.atlas_import import import_all_datasets

    try:
        import_all_datasets(only_if_empty=True)
    except (OSError, ValueError):
        pass


class MyappConfig(AppConfig):
    name = 'myapp'

    def ready(self):
        post_migrate.connect(
            create_roles,
            sender=self,
            dispatch_uid='myapp.create_roles',
        )
        post_migrate.connect(
            seed_initial_datasets,
            sender=self,
            dispatch_uid='myapp.seed_initial_datasets',
        )
