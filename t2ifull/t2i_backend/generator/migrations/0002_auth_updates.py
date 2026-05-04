from django.contrib.auth.hashers import make_password
from django.db import migrations, models


def seed_default_admin(apps, schema_editor):
    AdminAccount = apps.get_model("generator", "AdminAccount")

    for admin in AdminAccount.objects.filter(email__isnull=True):
        admin.email = f"{admin.username or 'admin'}{admin.admin_id}@local.admin"
        admin.save(update_fields=["email"])

    for admin in AdminAccount.objects.filter(email=""):
        admin.email = f"{admin.username or 'admin'}{admin.admin_id}@local.admin"
        admin.save(update_fields=["email"])

    admin_account = (
        AdminAccount.objects.filter(username="admin").first()
        or AdminAccount.objects.filter(email="admin@gmail.com").first()
    )

    if admin_account is None:
        AdminAccount.objects.create(
            name="Main Admin",
            username="admin",
            email="admin@gmail.com",
            password=make_password("123456"),
        )
        return

    admin_account.name = "Main Admin"
    admin_account.username = "admin"
    admin_account.email = "admin@gmail.com"
    admin_account.password = make_password("123456")
    admin_account.save(update_fields=["name", "username", "email", "password"])


class Migration(migrations.Migration):

    dependencies = [
        ("generator", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="appuser",
            name="email",
            field=models.EmailField(max_length=100, unique=True),
        ),
        migrations.AlterField(
            model_name="appuser",
            name="username",
            field=models.CharField(max_length=150, unique=True),
        ),
        migrations.AddField(
            model_name="adminaccount",
            name="email",
            field=models.EmailField(blank=True, max_length=100, null=True),
        ),
        migrations.AlterField(
            model_name="adminaccount",
            name="username",
            field=models.CharField(max_length=50, unique=True),
        ),
        migrations.RunPython(seed_default_admin, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="adminaccount",
            name="email",
            field=models.EmailField(max_length=100, unique=True),
        ),
    ]
