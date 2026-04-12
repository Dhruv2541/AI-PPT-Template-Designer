"""
seeds/seed_prebuilt_templates.py
Script to populate prebuilt templates into the database.

Usage:
    python seeds/seed_prebuilt_templates.py
"""
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app import create_app, db
from models import PrebuiltTemplate


SAMPLE_TEMPLATES = [
    {
        'name': 'Startup Pitch Deck',
        'description': 'Professional pitch deck template for startup presentations. '
                      'Includes slides for problem, solution, market size, traction, team, and financials.',
        'preview_image_url': '/static/previews/startup-pitch-deck.png',
        'ppt_file_url': 'https://storage.supabase.co/object/public/ppt-templates/startup-pitch-deck.pptx'
    },
    {
        'name': 'Marketing Presentation',
        'description': 'Comprehensive marketing presentation template with campaign overview, '
                      'target audience, strategy, timeline, and ROI tracking slides.',
        'preview_image_url': '/static/previews/marketing-presentation.png',
        'ppt_file_url': 'https://storage.supabase.co/object/public/ppt-templates/marketing-presentation.pptx'
    },
    {
        'name': 'Education Slides',
        'description': 'Clean and modern education template perfect for lectures and training sessions. '
                      'Features slide layouts for content, examples, exercises, and Q&A.',
        'preview_image_url': '/static/previews/education-slides.png',
        'ppt_file_url': 'https://storage.supabase.co/object/public/ppt-templates/education-slides.pptx'
    }
]


def seed_templates():
    """Insert sample prebuilt templates into the database."""
    app = create_app()

    with app.app_context():
        try:
            # Check if templates already exist
            existing_count = PrebuiltTemplate.query.count()
            if existing_count > 0:
                print(f'✓ Database already contains {existing_count} prebuilt templates')
                response = input('Do you want to re-seed? (yes/no): ').strip().lower()
                if response != 'yes':
                    print('Skipping re-seed.')
                    return

                # Clear existing templates
                PrebuiltTemplate.query.delete()
                print('✓ Cleared existing prebuilt templates')

            # Add new templates
            for template_data in SAMPLE_TEMPLATES:
                template = PrebuiltTemplate(
                    name=template_data['name'],
                    description=template_data['description'],
                    preview_image_url=template_data['preview_image_url'],
                    ppt_file_url=template_data['ppt_file_url']
                )
                db.session.add(template)
                print(f'  → Added: {template_data["name"]}')

            db.session.commit()
            print(f'\n✓ Successfully seeded {len(SAMPLE_TEMPLATES)} prebuilt templates')

        except Exception as e:
            db.session.rollback()
            print(f'✗ Error seeding templates: {e}')
            sys.exit(1)


if __name__ == '__main__':
    print('PPT Template Designer - Prebuilt Templates Seeder\n')
    seed_templates()
