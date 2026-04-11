from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("instruments", "0001_initial")]

    operations = [
        migrations.AlterField(
            model_name="instrument",
            name="market",
            field=models.CharField(
                choices=[
                    ("TWSE", "Taiwan Stock Exchange"),
                    ("TPEX", "Taipei Exchange"),
                    ("NYSE", "New York Stock Exchange"),
                    ("NASDAQ", "NASDAQ"),
                ],
                max_length=8,
            ),
        ),
    ]
