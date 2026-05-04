from django.contrib.auth.hashers import check_password, make_password
from django.db import models


class AppUser(models.Model):
    id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(max_length=100, unique=True)
    password = models.CharField(max_length=128)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "user"
        ordering = ["username"]

    def __str__(self) -> str:
        return self.username

    def set_password(self, raw_password: str) -> None:
        self.password = make_password(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password(raw_password, self.password)


class Prompt(models.Model):
    prompt_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="prompts",
        db_column="user_id",
        null=True,
        blank=True,
    )
    prompt_text = models.TextField()
    enhanced_prompt = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "prompt"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.prompt_text[:50]


class Image(models.Model):
    image_id = models.AutoField(primary_key=True)
    prompt = models.ForeignKey(
        Prompt,
        on_delete=models.CASCADE,
        related_name="images",
        db_column="prompt_id",
    )
    image_url = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "image"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Image {self.image_id}"


class Favorite(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="favorites",
        db_column="user_id",
    )
    image = models.ForeignKey(
        Image,
        on_delete=models.CASCADE,
        related_name="favorites",
        db_column="image_id",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "favorite"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "image"],
                name="unique_favorite_per_user_image",
            )
        ]
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.user} -> {self.image}"


class AdminAccount(models.Model):
    admin_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    username = models.CharField(max_length=50, unique=True)
    email = models.EmailField(max_length=100, unique=True)
    password = models.CharField(max_length=128)

    class Meta:
        db_table = "admin"
        ordering = ["username"]

    def __str__(self) -> str:
        return self.username

    def set_password(self, raw_password: str) -> None:
        self.password = make_password(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password(raw_password, self.password)


class Notification(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="notifications",
        db_column="user_id",
    )
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notification"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Notification {self.id} for {self.user}"


class Usage(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="usage_records",
        db_column="user_id",
    )
    generate_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "usage"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.user} ({self.generate_count})"
