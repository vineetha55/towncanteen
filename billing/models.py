from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid

# -----------------------------
# User Registration
# -----------------------------
class Registration(models.Model):
    First_name = models.CharField(max_length=200, null=True)
    Email = models.EmailField(max_length=200, null=True)
    Password = models.CharField(max_length=200, null=True)
    Mobile_Number = models.CharField(max_length=200, null=True)
    address = models.CharField(max_length=200, null=True)
    gstin = models.CharField(max_length=200, null=True)
    Registration_date = models.DateField( null=True, blank=True)
    Image = models.ImageField(upload_to='images/', null=True, blank=True)
    User_role = models.CharField(max_length=200, null=True)  # e.g., 'owner', 'staff'
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)

    def __str__(self):
        return self.First_name or (self.user.username if self.user else "Unknown User")

class StaffProfile(models.Model):
    registration = models.ForeignKey(Registration, on_delete=models.CASCADE, related_name='staff_members', null=True, blank=True)
    name = models.CharField(max_length=200, null=True)
    username = models.CharField(max_length=20, null=True)
    password = models.CharField(max_length=128, null=True)  # store hashed passwords
    phone_number = models.CharField(max_length=20, null=True)
    role = models.CharField(max_length=100, null=True, blank=True)
    image = models.ImageField(upload_to="staff_images/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    def __str__(self):
        return f"{self.name} ({self.role})"

# -----------------------------
# Category Model
# -----------------------------



class Category(models.Model):
    name = models.CharField(max_length=100, null=True, blank=True)
    image = models.ImageField(upload_to='category_images/', null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='categories', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    is_available = models.BooleanField(default=True, null=True, blank=True)

    def __str__(self):
        status = "Available" if self.is_available else "Unavailable"
        return f"{self.name} ({status})"



# -----------------------------
# Product Model
# -----------------------------
class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products', null=True, blank=True)
    name = models.CharField(max_length=200, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stock = models.PositiveIntegerField(default=0, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    image = models.ImageField(upload_to='product_images/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='products', null=True, blank=True)
    is_available = models.BooleanField(default=True, null=True, blank=True)

    def __str__(self):
        status = "Available" if self.is_available else "Unavailable"
        return f"{self.name} ({status})"

# -----------------------------
# GST Setting
# -----------------------------
class GSTSetting(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    is_enabled = models.BooleanField(default=True, help_text="Enable or disable GST globally")
    gst_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=18.00, help_text="Default GST %")

    def __str__(self):
        return f"GST {'Enabled' if self.is_enabled else 'Disabled'} ({self.gst_percentage}%)"





# -------------------------------
# CUSTOMER MODEL
# -------------------------------
from django.db import models

class Customer(models.Model):
    name = models.CharField(max_length=255)
    address = models.TextField(null=True, blank=True)
    contact = models.CharField(max_length=20, null=True, blank=True)

    def __str__(self):
        return f"{self.name} ({self.contact})"



# -------------------------------
# ORDER MODELS
# -------------------------------
from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal
from django.utils import timezone


class Order(models.Model):
    bill_id = models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    staff = models.ForeignKey('StaffProfile', null=True, blank=True, on_delete=models.SET_NULL)
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='orders_created')
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.SET_NULL, related_name='orders')
    created_at = models.DateTimeField(auto_now_add=True)
    token_no = models.IntegerField(default=0, blank=True, null=True)
    payment_method = models.CharField(max_length=10, null=True, blank=True, default='CASH')

    # PRICE DETAILS
    discount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    service_charge = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    round_off = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    gst_enabled = models.BooleanField(default=True)
    sgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cgst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    # STATUS
    is_new = models.BooleanField(default=True, blank=True, null=True)
    is_acknowledged = models.BooleanField(default=False)
    pending_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    def __str__(self):
        return f"Order #{self.id} - Customer: {self.customer}"

    # -------------------------------
    # PROPERTIES
    # -------------------------------
    @property
    def subtotal(self):
        return sum(item.subtotal for item in self.items.all())

    @property
    def grand_total(self):
        total = self.subtotal + self.service_charge - self.discount + self.round_off
        return total + self.sgst_amount + self.cgst_amount

    @property
    def total_paid(self):
        cash = sum(p.amount for p in getattr(self, 'cash_payments', []).all())
        upi = sum(p.amount for p in getattr(self, 'upi_payments', []).all())
        card = sum(p.amount for p in getattr(self, 'card_payments', []).all())
        credit = sum(p.amount for p in getattr(self, 'credit_payments', []).all())
        return cash + upi + card + credit

    @property
    def calculated_pending(self):
        return max(self.grand_total - self.total_paid, Decimal("0.00"))


# -------------------------------
# ORDER ITEM
# -------------------------------
class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey('Product', null=True, blank=True, on_delete=models.SET_NULL)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=12, decimal_places=2)

    @property
    def subtotal(self):
        return (self.quantity * self.price).quantize(Decimal('0.01'))

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"


class CancelledOrder(models.Model):
    # Reference to original data
    original_order_id = models.IntegerField()
    token_no = models.IntegerField(null=True, blank=True)
    customer_name = models.CharField(max_length=255, null=True, blank=True)
    
    # Financial Snapshot
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=50, null=True, blank=True)
    
    # Archival Data
    items_snapshot = models.JSONField(help_text="Snapshot of products, quantities, and prices")
    cancelled_by = models.ForeignKey(User, on_delete=models.CASCADE)
    cancelled_at = models.DateTimeField(auto_now_add=True)
    

# -------------------------------
# -------------------------------
# CREDIT ACCOUNT
# -------------------------------
class CreditAccount(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='credit_accounts')
    total_credit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    used_credit = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    @property
    def available_credit(self):
        return max(self.total_credit - self.used_credit, Decimal('0.00'))

    def add_credit_usage(self, amount):
        amount = Decimal(amount)
        if amount < 0:
            raise ValueError("Credit usage cannot be negative")
        if amount > self.available_credit:
            raise ValueError(f"Amount exceeds available credit ({self.available_credit})")
        self.used_credit += amount
        self.save()

    def __str__(self):
        return f"{self.customer.name} - Available ₹{self.available_credit}"


# -------------------------------
# PAYMENT MODELS
# -------------------------------
class CashPayment(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='cash_payments')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Cash ₹{self.amount}"


class UPIPayment(models.Model):
    UPI_APPS = [
        ('PHONEPE', 'PhonePe'),
        ('PAYTM', 'Paytm'),
        ('GPAY', 'Google Pay'),
    ]
    upi_app = models.CharField(max_length=20, choices=UPI_APPS)
    card_type = models.CharField(max_length=20, null=True, blank=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='upi_payments')
    
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.upi_app} ₹{self.amount}"


class CardPayment(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='card_payments')
    card_type = models.CharField(max_length=20, null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.card_type} ₹{self.amount}"


from decimal import Decimal
from django.db import models
from django.db.models import Sum
from django.utils import timezone

from decimal import Decimal
from django.db import models
from django.db.models import Sum

class CreditPayment(models.Model):
    order = models.ForeignKey(
        'Order',
        on_delete=models.CASCADE,
        related_name='credit_payments'
    )

    credit_account = models.ForeignKey(
        'CreditAccount',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='credit_payments'
    )

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    is_partial = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Credit ₹{self.amount} | Remaining ₹{self.remaining_amount}"

    # -------------------------------------------------------
    # TOTAL REPAID
    # -------------------------------------------------------
    @property
    def total_repaid(self):
        total = self.repayments.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        return total.quantize(Decimal('0.01'))

    # -------------------------------------------------------
    # REMAINING AMOUNT
    # -------------------------------------------------------
    @property
    def remaining_amount(self):
        remaining = self.amount - self.total_repaid
        return max(remaining, Decimal('0.00')).quantize(Decimal('0.01'))

    # -------------------------------------------------------
    # AUTO UPDATE PARTIAL STATUS
    # -------------------------------------------------------
    def update_status(self):
        """
        Call after every repayment to auto-update is_partial.
        """
        self.is_partial = self.remaining_amount > Decimal('0.00')
        self.save(update_fields=['is_partial'])
from decimal import Decimal
from django.db import models, transaction

# --- existing models: Order, CreditPayment, CreditAccount assumed present above ---

class CreditRepayment(models.Model):
    REPAY_METHODS = [
        ('CASH', 'Cash'),
        ('UPI', 'UPI'),
        ('CARD', 'Card'),
    ]

    UPI_APPS = [
        ('PHONEPE', 'PhonePe'),
        ('PAYTM', 'Paytm'),
        ('GPAY', 'Google Pay'),
    ]

    order = models.ForeignKey('Order', on_delete=models.CASCADE, related_name='credit_repayments')
    credit_payment = models.ForeignKey('CreditPayment', on_delete=models.CASCADE, related_name='repayments')
    repayment_method = models.CharField(max_length=10, choices=REPAY_METHODS)
    upi_app = models.CharField(max_length=20, choices=UPI_APPS, null=True, blank=True)
    card_type = models.CharField(max_length=50, null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return f"Repayment ₹{self.amount} via {self.repayment_method} (CP #{self.credit_payment_id})"



# -------------------------------
# PENDING PAYMENT (SUMMARY JSON)
# -------------------------------
class PendingPayment(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="pending_payment")
    payments = models.JSONField(default=list, blank=True)  # Stores all payment details
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Pending Payment for Order #{self.order.id}"


# -------------------------------
# OPTIONAL SPLIT PAYMENT TABLE (SUMMARY)
# -------------------------------
class SplitPayment(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="split_payments")
    cash_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    credit_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    gpay_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    phonepe_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    paytm_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    axis_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    hdfc_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    icici_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    sbi_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    remaining_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    def __str__(self):
        return f"Split Payment for Order #{self.order.id}"



class CashIn(models.Model):
    PAYMENT_TYPES = [
        ('cash', 'Cash'),
        ('upi', 'UPI'),
        ('card', 'Card'),
    ]

    UPI_APPS = [
        ('PHONEPE', 'PhonePe'),
        ('PAYTM', 'Paytm'),
        ('GPAY', 'Google Pay'),
    ]

    CARD_TYPES = [
        ('AXIS', 'Axis Bank'),
        ('HDFC', 'HDFC Bank'),
        ('ICICI', 'ICICI Bank'),
        ('SBI', 'State Bank of India'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    payment_type = models.CharField(max_length=10, choices=PAYMENT_TYPES, default='cash')
    upi_app = models.CharField(max_length=20, choices=UPI_APPS, null=True, blank=True)
    card_type = models.CharField(max_length=20, choices=CARD_TYPES, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    unit_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    manual_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.user} - {self.payment_type} - {self.unit_amount}"

from django.contrib.auth.models import User
from django.db import models
from decimal import Decimal



from django.contrib.auth.models import User
class CashOut(models.Model):
    PAYMENT_TYPES = [
        ('cash', 'Cash'),
        ('upi', 'UPI'),
        ('card', 'Card'),
    ]

    UPI_APPS = [
        ('PHONEPE', 'PhonePe'),
        ('PAYTM', 'Paytm'),
        ('GPAY', 'Google Pay'),
    ]

    CARD_TYPES = [
        ('AXIS', 'Axis Bank'),
        ('HDFC', 'HDFC Bank'),
        ('ICICI', 'ICICI Bank'),
        ('SBI', 'State Bank of India'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)    
    payment_type = models.CharField(max_length=10, choices=PAYMENT_TYPES, default='cash', null=True, blank=True)
    upi_app = models.CharField(max_length=20, choices=UPI_APPS, null=True, blank=True)
    card_type = models.CharField(max_length=20, choices=CARD_TYPES, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    unit_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True,null=True, blank=True)
    manual_date = models.DateField(null=True, blank=True)

    def __str__(self):
        username = self.user.username if self.user else "NoUser"
        return f"{username} - {self.payment_type} - {self.unit_amount}"
from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal
from django.utils import timezone


class DailyBalance(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True
    )

    date = models.DateField(
        default=timezone.localdate, null=True, blank=True
    )

    shift_number = models.PositiveIntegerField(
        default=1, null=True, blank=True
    )

    is_closed = models.BooleanField(
        default=False, null=True, blank=True
    )

    opening_balance = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=Decimal("0.00"), null=True, blank=True
    )

    cash_in = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=Decimal("0.00"), null=True, blank=True
    )

    cash_out = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=Decimal("0.00"), null=True, blank=True
    )

    system_cash_total = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=Decimal("0.00"), null=True, blank=True
    )

    total_cash = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=Decimal("0.00"), null=True, blank=True
    )
    closing_balance = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=Decimal("0.00"), null=True, blank=True
    )

    denomination_total = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=Decimal("0.00"), null=True, blank=True
    )

    balance_difference = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=Decimal("0.00"), null=True, blank=True
    )

    excess = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=Decimal("0.00"), null=True, blank=True
    )

    short = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=Decimal("0.00"), null=True, blank=True
    )
    note = models.CharField(
        max_length=300, null=True, blank=True
    )
    created_at = models.DateTimeField(
        auto_now_add=True, null=True, blank=True
    )

    def __str__(self):
        return f"{self.user} - {self.date} - Shift {self.shift_number}"

    class Meta:
        ordering = ["-date", "-shift_number"]
        verbose_name = "Daily Balance"
        verbose_name_plural = "Daily Balances"



class Transaction(models.Model):
    TRANSACTION_TYPES = [
        ('collection', 'Collection'),
        ('payment', 'Payment'),
        ('receipt', 'Receipt'),
        ('office', 'Office Amount')
    ]
    shift = models.ForeignKey(DailyBalance, on_delete=models.CASCADE, related_name="transactions", null=True, blank=True)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES, null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), null=True, blank=True)

    def __str__(self):
        return f"{self.transaction_type} - {self.amount}"


class Denomination(models.Model):
    shift = models.ForeignKey(DailyBalance, on_delete=models.CASCADE, related_name="denominations", null=True, blank=True)
    value = models.PositiveIntegerField( null=True, blank=True)
    count = models.PositiveIntegerField(default=0, null=True, blank=True)

    @property
    def total(self):
        return self.value * self.count

    def __str__(self):
        return f"{self.value} x {self.count} = {self.total}"


# ---------------------------------------------------------
# CategorySupplier Model
# ---------------------------------------------------------
class CategorySupplier(models.Model):
    name = models.CharField(max_length=100, null=True, blank=True)
    image = models.ImageField(upload_to='category_supplier_images/', null=True, blank=True)
    
    # Created by which Registration user
    created_by = models.ForeignKey(
        Registration,
        on_delete=models.CASCADE,
        related_name='supplier_categories',
        null=True,
        blank=True
    )
    
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    is_available = models.BooleanField(default=True, null=True, blank=True)

    def __str__(self):
        status = "Available" if self.is_available else "Unavailable"
        return f"{self.name} ({status})"

    class Meta:
        verbose_name = "Supplier Category"
        verbose_name_plural = "Supplier Categories"


# ---------------------------------------------------------
# ProductSupplier Model
# ---------------------------------------------------------
class ProductSupplier(models.Model):
    category_supplier = models.ForeignKey(
        CategorySupplier,
        on_delete=models.CASCADE,
        related_name='products',
        null=True,
        blank=True
    )

    created_by = models.ForeignKey(
        Registration,
        on_delete=models.CASCADE,
        related_name='supplier_products',
        null=True,
        blank=True
    )

    name = models.CharField(max_length=200, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stock = models.PositiveIntegerField(default=0, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    image = models.ImageField(upload_to='product_supplier_images/', null=True, blank=True)

    hsn_code = models.CharField(max_length=50, null=True, blank=True)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    is_available = models.BooleanField(default=True, null=True, blank=True)

    def __str__(self):
        status = "Available" if self.is_available else "Unavailable"
        return f"{self.name} ({status})"

    class Meta:
        verbose_name = "Supplier Product"
        verbose_name_plural = "Supplier Products"


# ---------------------------------------------------------
# SupplierOrder Model
# ---------------------------------------------------------


from django.db import models


class SupplierOrder(models.Model):

    # ----------------------------
    # ORDER STATUS
    # ----------------------------
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    # ----------------------------
    # MAIN PAYMENT TYPE
    # ----------------------------
    PAYMENT_TYPE_CHOICES = [
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('upi', 'UPI'),
        ('credit', 'Credit'),
        ('split', 'Split Payment'),
    ]

    # ----------------------------
    # CARD BANK OPTIONS
    # ----------------------------
    CARD_TYPE_CHOICES = [
        ('sbi', 'SBI'),
        ('federal', 'Federal Bank'),
        ('axis', 'Axis Bank'),
    ]

    # ----------------------------
    # UPI OPTIONS
    # ----------------------------
    UPI_TYPE_CHOICES = [
        ('gpay', 'Google Pay'),
        ('phonepe', 'PhonePe'),
        ('paytm', 'Paytm'),
    ]

    # ----------------------------
    # SPLIT PAYMENT TYPES
    # ----------------------------
    SPLIT_TYPE_CHOICES = [
        ('cash_card', 'Cash + Card'),
        ('cash_upi', 'Cash + UPI'),
        ('card_upi', 'Card + UPI'),
        ('cash_card_upi', 'Cash + Card + UPI'),
    ]

    created_by = models.ForeignKey(
        Registration,
        on_delete=models.CASCADE,
        related_name='supplier_orders',
        null=True,
        blank=True
    )

    products = models.ManyToManyField(
        ProductSupplier,
        through='SupplierOrderItem',
        related_name='orders'
    )

    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    # ----------------------------
    # PAYMENT INFO
    # ----------------------------
    payment_type = models.CharField(
        max_length=20,
        choices=PAYMENT_TYPE_CHOICES,
        default='cash'
    )

    split_type = models.CharField(
        max_length=30,
        choices=SPLIT_TYPE_CHOICES,
        null=True,
        blank=True
    )

    # ----------------------------
    # CARD DETAILS
    # ----------------------------
    card_type = models.CharField(
        max_length=20,
        choices=CARD_TYPE_CHOICES,
        null=True,
        blank=True
    )

    # ----------------------------
    # UPI DETAILS
    # ----------------------------
    upi_type = models.CharField(
        max_length=20,
        choices=UPI_TYPE_CHOICES,
        null=True,
        blank=True
    )

    # ----------------------------
    # PAYMENT AMOUNTS
    # ----------------------------
    cash_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    card_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    upi_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    # ----------------------------
    # CREDIT SUPPORT
    # ----------------------------
    credit_due_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Order #{self.id} | {self.payment_type} | ₹{self.total_amount}"

    class Meta:
        verbose_name = "Supplier Order"
        verbose_name_plural = "Supplier Orders"
class SupplierOrderItem(models.Model):
    order = models.ForeignKey(
        SupplierOrder,
        on_delete=models.CASCADE,
        related_name='items'
    )
    product = models.ForeignKey(ProductSupplier, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"

    class Meta:
        verbose_name = "Supplier Order Item"
        verbose_name_plural = "Supplier Order Items"


from django.db import models, transaction
from django.contrib.auth.models import User
from django.utils import timezone
from django.db import models, transaction
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError

from django.db import models, transaction
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone


# =====================================
# WASTAGE MASTER (Header)
# =====================================
class Wastage(models.Model):

    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="wastage_entries"
    )

    manual_date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Wastage #{self.id} - {self.manual_date}"


# =====================================
# WASTAGE ITEM (Multiple Products)
# =====================================
class WastageItem(models.Model):



    wastage = models.ForeignKey(
        Wastage,
        on_delete=models.CASCADE,
        related_name="items"
    )

    product = models.ForeignKey(
        'Product',
        on_delete=models.CASCADE,
        related_name="wastage_items"
    )

    quantity = models.PositiveIntegerField(default=1)



    # -------------------------
    # VALIDATION
    # -------------------------
    def clean(self):
        if self.quantity <= 0:
            raise ValidationError("Quantity must be greater than zero.")

        if self.quantity > self.product.stock:
            raise ValidationError(
                f"Not enough stock for {self.product.name}."
            )

    # -------------------------
    # SAVE WITH STOCK LOGIC
    # -------------------------
    def save(self, *args, **kwargs):

        self.clean()

        with transaction.atomic():

            # If updating, restore old stock first
            if self.pk:
                old = WastageItem.objects.get(pk=self.pk)
                self.product.stock += old.quantity

            # Deduct stock
            self.product.stock -= self.quantity
            self.product.save(update_fields=["stock"])

            super().save(*args, **kwargs)

    # -------------------------
    # DELETE WITH RESTORE
    # -------------------------
    def delete(self, *args, **kwargs):

        with transaction.atomic():
            self.product.stock += self.quantity
            self.product.save(update_fields=["stock"])

            super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} - {self.quantity}"


from django.db import models
from django.contrib.auth.models import User

class Income(models.Model):
    registration = models.ForeignKey(
        Registration,
        on_delete=models.CASCADE,
        related_name='incomes'
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    source = models.CharField(max_length=255)  # e.g., Sales, Service, Interest
    description = models.TextField(blank=True, null=True)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Income - {self.source} - ₹{self.amount}"

class Expense(models.Model):
    registration = models.ForeignKey(
        Registration,
        on_delete=models.CASCADE,
        related_name='expenses'
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.CharField(max_length=255)  # e.g., Rent, Salary, Electricity
    description = models.TextField(blank=True, null=True)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Expense - {self.category} - ₹{self.amount}"

from django.db import models
from django.utils import timezone

class EmployeeOrder(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    PAYMENT_TYPE_CHOICES = [
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('upi', 'UPI'),
        ('credit', 'Credit'),
        ('split', 'Split Payment'),
    ]

    CARD_TYPE_CHOICES = [
        ('sbi', 'SBI'),
        ('federal', 'Federal Bank'),
        ('axis', 'Axis Bank'),
    ]

    UPI_TYPE_CHOICES = [
        ('gpay', 'Google Pay'),
        ('phonepe', 'PhonePe'),
        ('paytm', 'Paytm'),
    ]

    created_by = models.ForeignKey(
        'Registration', on_delete=models.CASCADE,
        related_name='employee_orders', null=True, blank=True
    )

    products = models.ManyToManyField(
        'Product',
        through='EmployeeOrderItem',
        related_name='employee_orders'
    )

    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPE_CHOICES, default='cash')
    card_type = models.CharField(max_length=20, choices=CARD_TYPE_CHOICES, null=True, blank=True)
    upi_type = models.CharField(max_length=20, choices=UPI_TYPE_CHOICES, null=True, blank=True)
    cash_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    card_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    upi_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    credit_due_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Order #{self.id} | {self.payment_type} | ₹{self.total_amount}"


class EmployeeOrderItem(models.Model):
    order = models.ForeignKey(EmployeeOrder, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('Product', on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"