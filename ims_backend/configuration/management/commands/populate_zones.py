"""
Django management command to populate the Zone table with initial data.

Usage:
    python manage.py populate_zones
"""
from django.core.management.base import BaseCommand
from configuration.models import Zone


class Command(BaseCommand):
    help = 'Populate Zone table with initial data'

    def handle(self, *args, **options):
        """
        Populate the Zone table with predefined zone data.
        """
        # Define the zone data
        zones_data = [
            {'zone_eng': 'DC-1', 'zone_hn': 'डीसी-1'},
            {'zone_eng': 'DC-2', 'zone_hn': 'डीसी-2'},
            {'zone_eng': 'DC-3', 'zone_hn': 'डीसी-3'},
            {'zone_eng': 'DC-4', 'zone_hn': 'डीसी-4'},
        ]


        self.stdout.write(self.style.WARNING('Starting Zone data population...'))

        created_count = 0
        updated_count = 0
        
        for zone_data in zones_data:
            zone, created = Zone.objects.update_or_create(
                zone_eng=zone_data['zone_eng'],
                defaults={'zone_hn': zone_data['zone_hn']}
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Created: {zone.zone_eng} ({zone.zone_hn})')
                )
            else:
                updated_count += 1
                self.stdout.write(
                    self.style.WARNING(f'→ Updated: {zone.zone_eng} ({zone.zone_hn})')
                )

        self.stdout.write(self.style.SUCCESS(f'\n✓ Zone data population completed!'))
        self.stdout.write(self.style.SUCCESS(f'  Created: {created_count} zones'))
        self.stdout.write(self.style.SUCCESS(f'  Updated: {updated_count} zones'))
        self.stdout.write(self.style.SUCCESS(f'  Total: {created_count + updated_count} zones'))
