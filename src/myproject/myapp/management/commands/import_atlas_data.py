from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from myapp.services.atlas_import import (
    default_campaigns_path,
    default_exclusion_log_path,
    default_reports_path,
    import_all_datasets,
)


class Command(BaseCommand):
    help = "Import campaigns, reports, and excluded campaigns from the Atlas JSON datasets."

    def add_arguments(self, parser):
        parser.add_argument("--campaigns-file", type=Path, default=default_campaigns_path())
        parser.add_argument("--reports-file", type=Path, default=default_reports_path())
        parser.add_argument("--exclusion-file", type=Path, default=default_exclusion_log_path())
        parser.add_argument(
            "--if-empty",
            action="store_true",
            help="Import each dataset only if its corresponding table is currently empty.",
        )

    def handle(self, *args, **options):
        try:
            counts = import_all_datasets(
                campaigns_path=options["campaigns_file"],
                reports_path=options["reports_file"],
                exclusion_path=options["exclusion_file"],
                only_if_empty=options["if_empty"],
            )
        except (OSError, ValueError) as error:
            raise CommandError(str(error)) from error

        self.stdout.write(
            self.style.SUCCESS(
                f"Imported {counts['campaigns']} campaigns, "
                f"{counts['reports']} reports, and "
                f"{counts['excluded_campaigns']} excluded campaigns."
            )
        )
