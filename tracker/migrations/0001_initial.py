from django.db import migrations, models
class Migration(migrations.Migration):
    initial=True
    dependencies=[]
    operations=[migrations.CreateModel(name="MissingShipment",fields=[
        ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
        ("tracking_number",models.CharField(max_length=50,unique=True)),
        ("carrier",models.CharField(max_length=100)),
        ("origin",models.CharField(blank=True,max_length=100)),
        ("destination",models.CharField(max_length=100)),
        ("last_scan_date",models.DateField(blank=True,null=True)),
        ("last_location",models.CharField(blank=True,max_length=150)),
        ("full_name",models.CharField(max_length=120)),
        ("email",models.EmailField(max_length=254)),
        ("phone",models.CharField(blank=True,max_length=20)),
        ("role",models.CharField(blank=True,max_length=50)),
        ("issue",models.CharField(max_length=100)),
        ("details",models.TextField(max_length=300)),
        ("created_at",models.DateTimeField(auto_now_add=True)),
        ("updated_at",models.DateTimeField(auto_now=True)),
    ],options={"ordering":["-created_at"]})]
