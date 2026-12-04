from django.db import models
from django.utils import timezone


class GarmentType(models.Model):
    """Справочник базовых изделий и нормативных минут (SMV) по 3 этапам."""
    code = models.SlugField(unique=True, max_length=32)  # например: tshirt, hoodie
    name_uz = models.CharField("Nomi (UZ)", max_length=100)
    name_ru = models.CharField("Название (RU)", max_length=100)
    name_en = models.CharField("Name (EN)", max_length=100)

    smv_cutting = models.FloatField("SMV Раскрой (мин)", default=1.2)
    smv_sewing = models.FloatField("SMV Пошив (мин)", default=7.0)
    smv_finishing = models.FloatField("SMV Отделка и упаковка (мин)", default=1.5)

    def __str__(self):
        return f"{self.name_ru} ({self.code})"


class Factory(models.Model):
    """Швейная фабрика с мощностями и тремя проверяемыми статусами."""
    name = models.CharField("Название фабрики", max_length=150)
    district = models.CharField("Район Намангана", max_length=100)
    specializations = models.ManyToManyField(GarmentType, related_name="factories", blank=True)

    moq = models.PositiveIntegerField("Минимальный заказ (MOQ)", default=3000)
    lines_total = models.PositiveSmallIntegerField("Всего линий", default=4)
    lines_free = models.PositiveSmallIntegerField("Свободных линий", default=2)
    efficiency = models.FloatField("Эффективность цеха (E)", default=0.70)

    # Текущий штат по 3 цехам
    staff_cutting = models.PositiveSmallIntegerField("Закройщиков в штате", default=4)
    staff_sewing = models.PositiveSmallIntegerField("Швей в штате", default=20)
    staff_finishing = models.PositiveSmallIntegerField("Отделка/упаковка в штате", default=3)

    # Модуль 1: Три проверяемых статуса с датами актуальности
    verified_docs_date = models.DateField("Документы проверены", null=True, blank=True)
    verified_prod_date = models.DateField("Производство подтверждено", null=True, blank=True)
    completed_orders_count = models.PositiveIntegerField("Выполнено заказов", default=0)

    # Подтверждение мощностей через Telegram-бот
    last_tg_sync = models.DateTimeField("Последнее подтверждение в Telegram", default=timezone.now)

    @property
    def days_since_sync(self):
        return (timezone.now() - self.last_tg_sync).days

    def __str__(self):
        return f"{self.name} ({self.district})"


class Worker(models.Model):
    """Пул проверенных специалистов (Smart Workforce)."""
    ROLE_CHOICES = [
        ("cutting", "Раскрой / Bichish"),
        ("sewing", "Пошив / Tikish"),
        ("finishing", "Отделка и упаковка / Pardozlash"),
    ]
    VERIFICATION_LEVELS = [
        (1, "Уровень 1: Самооценка"),
        (2, "Уровень 2: Практический видео-тест"),
        (3, "Уровень 3: Отзыв фабрики после смены"),
    ]

    full_name = models.CharField("ФИО", max_length=150)
    role = models.CharField("Этап производства", max_length=20, choices=ROLE_CHOICES)
    skill_equipment = models.CharField("Операция и оборудование", max_length=150)
    district = models.CharField("Район проживания", max_length=100)
    experience_years = models.PositiveSmallIntegerField("Опыт (лет)", default=2)

    verification_level = models.PositiveSmallIntegerField(choices=VERIFICATION_LEVELS, default=1)
    match_score = models.PositiveSmallIntegerField("Рейтинг соответствия (%)", default=85)
    is_available = models.BooleanField("Свободен для смены", default=True)

    def __str__(self):
        return f"{self.full_name} — {self.get_role_display()}"


class Order(models.Model):
    """Заказ на пошив и результат проверки выполнимости."""
    STATUS_CHOICES = [
        ("draft", "Расчёт"),
        ("sent", "Отправлен на фабрику"),
        ("in_progress", "В работе"),
        ("completed", "Выполнен"),
    ]
    STAGE_CHOICES = [
        ("cutting", "01. Раскрой"),
        ("sewing", "02. Пошив"),
        ("qc", "03. ОТК"),
        ("packing", "04. Упаковка"),
    ]

    buyer_name = models.CharField("Заказчик / Бренд", max_length=150)
    garment = models.ForeignKey(GarmentType, on_delete=models.PROTECT)
    factory = models.ForeignKey(Factory, on_delete=models.SET_NULL, null=True, blank=True)

    quantity = models.PositiveIntegerField("Тираж (шт.)", default=20000)
    calendar_days = models.PositiveSmallIntegerField("Срок (календ. дней)", default=21)
    shift_hours = models.FloatField("Часов в смене", default=8.0)

    # Модуль 4: Контроль этапов
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    current_stage = models.CharField(max_length=20, choices=STAGE_CHOICES, default="cutting")
    progress_percent = models.PositiveSmallIntegerField("Готовность (%)", default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Заказ #{self.id}: {self.garment.name_ru} ({self.quantity} шт.)"


class ShiftBooking(models.Model):
    """Бронирование специалиста из пула под конкретный заказ фабрики."""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="bookings")
    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name="bookings")
    factory = models.ForeignKey(Factory, on_delete=models.CASCADE)
    booked_at = models.DateTimeField(auto_now_add=True)
    confirmed = models.BooleanField("Выход подтверждён", default=True)

    def __str__(self):
        return f"{self.worker.full_name} -> {self.factory.name} (Заказ #{self.order_id})"