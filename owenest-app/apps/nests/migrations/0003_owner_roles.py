from django.db import migrations
from django.db.models import F


def set_owner_roles(apps, schema_editor):
    Membership = apps.get_model("nests", "Membership")
    Membership.objects.filter(user_id=F("nest__created_by_id")).update(role="owner")


class Migration(migrations.Migration):
    dependencies = [("nests", "0002_alter_nest_options_membership_role_and_more")]

    operations = [migrations.RunPython(set_owner_roles, migrations.RunPython.noop)]
