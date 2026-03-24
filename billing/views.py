from django.shortcuts import render, redirect
from . models import *
from django.http import HttpResponse, HttpResponseRedirect
import datetime
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User, auth
from . decorators import *
from django.contrib import messages
from datetime import date
from django.core import serializers
import json
from django.core.files.storage import FileSystemStorage
from django.db.models import Q
from django.utils import timezone
from django.core.files.storage import FileSystemStorage, default_storage
from django.contrib.auth.hashers import make_password
from django.core.exceptions import MultipleObjectsReturned
from django.contrib.auth.hashers import make_password
from django.core.files.storage import FileSystemStorage
from django.contrib import messages, auth
from django.shortcuts import render, redirect
from datetime import datetime

from django.contrib.auth.models import User
from collections import defaultdict


from django.shortcuts import render, get_object_or_404, redirect
from decimal import Decimal
from .models import (
    Registration, StaffProfile, Category, Product, Order, SupplierOrder,
    DailyBalance, CashIn, CashOut
)
from decimal import Decimal
from datetime import datetime, timedelta
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Sum
from .models import Registration, StaffProfile, Category, Product, Order
from collections import defaultdict
from decimal import Decimal
from datetime import datetime, timedelta

from collections import defaultdict
from decimal import Decimal
from datetime import datetime, timedelta
from django.shortcuts import render
from django.db.models import Sum
from django.utils import timezone

from .models import (
    User, StaffProfile, Product, Category, Order,
    CashPayment, UPIPayment, CardPayment, CashIn, CashOut
)
from collections import defaultdict
from decimal import Decimal
from datetime import datetime, timedelta
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Sum
from .models import (
    User, StaffProfile, Product, Category,
    Order, CashPayment, UPIPayment, CardPayment,
    CashIn, CashOut
)

from django.shortcuts import render
from django.utils import timezone
from datetime import datetime, timedelta
from collections import defaultdict
from decimal import Decimal
from django.db.models import Sum
from .models import (
    Order, CancelledOrder, CashPayment, CashIn, CashOut,
    UPIPayment, CardPayment, Product, Category, StaffProfile
)
from django.contrib.auth.models import User

def admin_home(request):
    bok = Registration.objects.get(id=request.session['logg'])
    today = timezone.localdate()

    # =========================
    #       DATE FILTERS
    # =========================
    selected_filter = request.GET.get("filter", "today")
    start_date_str = request.GET.get("start")
    end_date_str = request.GET.get("end")

    if selected_filter == "today":
        start = end = today
    elif selected_filter == "yesterday":
        start = end = today - timedelta(days=1)
    elif selected_filter == "weekly":
        start = today - timedelta(days=today.weekday())  # Monday
        end = start + timedelta(days=6)  # Sunday
    elif selected_filter == "monthly":
        start = today.replace(day=1)
        end = today
    elif selected_filter == "yearly":
        start = today.replace(month=1, day=1)
        end = today
    elif selected_filter == "custom" and start_date_str and end_date_str:
        try:
            start = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            start = end = today
    else:
        start = end = today

    # =========================
    #   USERS / STAFF / PRODUCTS / CATEGORIES
    # =========================
    total_users = User.objects.count()
    total_staff = StaffProfile.objects.count()
    total_products = Product.objects.count()
    total_categories = Category.objects.count()

    # =========================
    #           ORDERS
    # =========================
    filtered_orders = Order.objects.filter(
        created_at__date__gte=start,
        created_at__date__lte=end
    )
    total_orders = filtered_orders.count()
    cancelled_orders = CancelledOrder.objects.filter(
        cancelled_at__date__gte=start,
        cancelled_at__date__lte=end
    ).count()

    # =========================
    #       TOTAL REVENUE
    # =========================
    total_revenue = Decimal("0.00")
    for order in filtered_orders:
        total_revenue += order.grand_total

    # =========================
    #          CASH TOTALS
    # =========================
    cash_order_total = CashPayment.objects.filter(order__in=filtered_orders).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")

    cashin_total = CashIn.objects.filter(
        payment_type="cash",
        created_at__date__gte=start,
        created_at__date__lte=end
    ).aggregate(total=Sum("unit_amount"))["total"] or Decimal("0.00")

    cashout_total = CashOut.objects.filter(
        payment_type="cash",
        created_at__date__gte=start,
        created_at__date__lte=end
    ).aggregate(total=Sum("unit_amount"))["total"] or Decimal("0.00")

    cash_total = cash_order_total + cashin_total - cashout_total

    # =========================
    #          UPI TOTALS
    # =========================
    upi_apps = ["GPAY", "PHONEPE", "PAYTM"]
    upi_totals = {app: Decimal("0.00") for app in upi_apps}

    for p in UPIPayment.objects.filter(order__in=filtered_orders):
        app = (p.upi_app or "").upper()
        if app in upi_totals:
            upi_totals[app] += p.amount

    for p in CashIn.objects.filter(
        payment_type="upi",
        created_at__date__gte=start,
        created_at__date__lte=end
    ):
        app = (p.upi_app or "").upper()
        if app in upi_totals:
            upi_totals[app] += p.unit_amount

    for p in CashOut.objects.filter(
        payment_type="upi",
        created_at__date__gte=start,
        created_at__date__lte=end
    ):
        app = (p.upi_app or "").upper()
        if app in upi_totals:
            upi_totals[app] -= p.unit_amount

    gpay_total = upi_totals["GPAY"]
    phonepe_total = upi_totals["PHONEPE"]
    paytm_total = upi_totals["PAYTM"]
    upi_total = gpay_total + phonepe_total + paytm_total

    # =========================
    #          CARD TOTALS
    # =========================
    card_banks = ["AXIS", "HDFC", "ICICI", "SBI"]
    card_totals = {bank: Decimal("0.00") for bank in card_banks}

    for p in CardPayment.objects.filter(order__in=filtered_orders):
        bank = (p.card_type or "").upper()
        if bank in card_totals:
            card_totals[bank] += p.amount

    for p in CashIn.objects.filter(
        payment_type="card",
        created_at__date__gte=start,
        created_at__date__lte=end
    ):
        bank = (p.card_type or "").upper()
        if bank in card_totals:
            card_totals[bank] += p.unit_amount

    for p in CashOut.objects.filter(
        payment_type="card",
        created_at__date__gte=start,
        created_at__date__lte=end
    ):
        bank = (p.card_type or "").upper()
        if bank in card_totals:
            card_totals[bank] -= p.unit_amount

    # =========================
    #        ORDERS TREND
    # =========================
    # Active Orders
    active_trend = defaultdict(Decimal)
    for order in filtered_orders.order_by("created_at"):
        active_trend[order.created_at.date()] += order.grand_total

    # Cancelled Orders
    cancelled_qs = CancelledOrder.objects.filter(
        cancelled_at__date__gte=start,
        cancelled_at__date__lte=end
    )
    cancelled_trend = defaultdict(Decimal)
    for c in cancelled_qs:
        cancelled_trend[c.cancelled_at.date()] += c.total_amount

    # Merge dates for chart
    all_dates = sorted(set(list(active_trend.keys()) + list(cancelled_trend.keys())))
    orders_trend_labels = [str(d) for d in all_dates]
    orders_trend_active = [float(active_trend.get(d, 0)) for d in all_dates]
    orders_trend_cancelled = [float(cancelled_trend.get(d, 0)) for d in all_dates]

    # =========================
    #           CONTEXT
    # =========================
    context = {
        "selected_filter": selected_filter,
        "start_date": start,
        "end_date": end,
        "bok": bok,

        "total_users": total_users,
        "total_staff": total_staff,
        "cancelled_orders": cancelled_orders,
        "total_products": total_products,
        "total_categories": total_categories,
        "total_orders": total_orders,
        "total_revenue": float(total_revenue),

        # Cash
        "cash_total": float(cash_total),
        "cashin_total": float(cashin_total),
        "cashout_total": float(cashout_total),

        # UPI
        "upi_total": float(upi_total),
        "gpay_total": float(gpay_total),
        "phonepe_total": float(phonepe_total),
        "paytm_total": float(paytm_total),

        # Cards
        "axis_total": float(card_totals["AXIS"]),
        "hdfc_total": float(card_totals["HDFC"]),
        "icici_total": float(card_totals["ICICI"]),
        "sbi_total": float(card_totals["SBI"]),

        # Chart
        "orders_trend_labels": orders_trend_labels,
        "orders_trend_active": orders_trend_active,
        "orders_trend_cancelled": orders_trend_cancelled,

        # Latest Orders
        "latest_orders": filtered_orders.order_by("-created_at")[:10],
    }

    return render(request, "admin_home.html", context)



def logged_out(request):
    del request.session['logg']
    auth.logout(request)
    if 'logg' in request.session:
        del request.session['logg']
        return redirect('home')
    return redirect('home')

def login(request):
    if request.method == 'POST':
        username = request.POST.get("user_name")
        password = request.POST.get("pword")
        user = auth.authenticate(username=username, password=password)
        if user is None:
            messages.error(request, 'Username or Password is Incorrect')
            return render(request, 'login.html')
        auth.login(request, user)

        try:
            registration = Registration.objects.get(user=user, Password=password)
            usertype = registration.User_role
            if usertype == 'admin':
                request.session['logg'] = registration.id
                return redirect("admin_home")
            elif usertype == 'employee':
                request.session['logg'] = registration.id
                registration.save()
                return redirect('employee_home')
            elif usertype == 'supplier':
                request.session['logg'] = registration.id
                registration.save()
                return redirect('supplier_home')
            else:
                messages.error(request, 'Your access to the website is blocked. Please contact admin')
                return render(request, 'login.html')
        except Registration.DoesNotExist:
            messages.error(request, 'Username or password entered is incorrect')
            return render(request, 'login.html')
        except MultipleObjectsReturned:

            registrations = Registration.objects.filter(user=user, Password=password)
            return render(request, 'choose_account.html', {'registrations': registrations})
    else:
        return render(request, 'login.html')


def delete_admin(request, id):
    bb1 = Registration.objects.get(id = id)
    User.objects.get(email = bb1.Email).delete()
    messages.success(request, 'You have successfully resigned from administration')
    return redirect('home')

def edit_admin(request):
    bok = Registration.objects.get(id=request.session['logg'])
    gtt = Registration.objects.filter(User_role = 'admin')
    bb1 = Registration.objects.get(User_role = 'admin')
    um = User.objects.get(email=bb1.Email)
    return render(request, 'update_adminn.html',{'bb1':bb1,'um':um,'gtt':gtt,'bok':bok})






def del_admin(request, id):
    bb1 = Registration.objects.get(id = id)
    User.objects.get(email = bb1.Email).delete()
    messages.success(request, 'Added successfully')
    return redirect('home')

from django.shortcuts import render, redirect
from django.contrib import messages, auth
from django.contrib.auth.hashers import make_password
from django.core.files.storage import FileSystemStorage

from django.contrib.auth.models import User
from datetime import datetime
def admin_rg(request):
    if request.method == 'POST':
        # Prevent multiple admins
        if Registration.objects.filter(User_role='admin').exists():
            messages.error(request, 'You are not allowed to be registered as admin')
            return redirect('home')

        # Collect form data
        first_name = request.POST.get('first_name')
        mobile_number = request.POST.get('mobile_number')
        email = request.POST.get('email')
        psw = request.POST.get('psw')
        photo = request.FILES.get('photo')
        admin_role = request.POST.get('adminn1')
        user_name = request.POST.get('user_name')
        gstin = request.POST.get('gstin')            # <-- NEW
        address = request.POST.get('address')        # <-- NEW
        current_date = datetime.now().strftime("%Y-%m-%d")

        # Check if email already registered
        if Registration.objects.filter(Email=email).exists():
            messages.error(request, 'User already exists')
            return render(request, 'register_admin.html')

        # Check if username taken
        if User.objects.filter(username=user_name).exists():
            messages.error(request, 'Username taken. Please try another')
            return render(request, 'register_admin.html')

        # Create user
        user = User.objects.create_user(username=user_name, email=email, password=psw)

        # Create registration record
        reg = Registration(
            First_name=first_name,
            Email=email,
            Password=psw,  # Should ideally not be stored in plain text
            Mobile_Number=mobile_number,
            Registration_date=current_date,
            User_role=admin_role,
            gstin=gstin,          # <-- NEW
            address=address,      # <-- NEW
            user=user
        )

        if photo:
            reg.Image = photo

        reg.save()
        messages.success(request, 'You have successfully registered as admin')
        return redirect('home')

    return render(request, 'register_admin.html')

from django.contrib import messages, auth
from django.contrib.auth.hashers import make_password
from django.shortcuts import render, redirect

from django.contrib.auth.models import User


def bnb(request):

    # ------------------ FETCH ADMIN ------------------
    try:
        admin_reg = Registration.objects.get(User_role='admin')
        admin_user = admin_reg.user
    except Registration.DoesNotExist:
        messages.error(request, "Admin user not found.")
        return redirect('home')

    # ------------------ POST UPDATE ------------------
    if request.method == 'POST':

        # Get form values
        first_name = request.POST.get('first')
        email = request.POST.get('em')
        password = request.POST.get('psw')
        username = request.POST.get('user_name')
        mobile_number = request.POST.get('mobile_number')
        address = request.POST.get('address')
        gstin = request.POST.get('gstin')
        photo = request.FILES.get('photo')

        # Check username duplication except current admin
        if User.objects.exclude(pk=admin_user.pk).filter(username=username).exists():
            messages.error(request, 'Username taken. Please try another.')
            return render(request, 'update_adminn.html', {
                'bb1': admin_reg,
                'um': admin_user
            })

        # ------------------ UPDATE USER MODEL ------------------
        admin_user.username = username
        admin_user.email = email

        if password:
            admin_user.password = make_password(password)

        admin_user.save()

        # Re-login if password updated
        if password:
            user = auth.authenticate(username=username, password=password)
            if user:
                auth.login(request, user)

        # ------------------ UPDATE REGISTRATION FIELDS ------------------
        admin_reg.First_name = first_name
        admin_reg.Email = email
        admin_reg.Mobile_Number = mobile_number
        admin_reg.address = address
        admin_reg.gstin = gstin

        if password:
            admin_reg.Password = password     # Recommendation: remove from model

        # ------------------ UPDATE IMAGE ------------------
        if photo:
            if admin_reg.Image:
                admin_reg.Image.delete(save=False)
            admin_reg.Image = photo

        admin_reg.save()

        # Update session
        request.session['logg'] = admin_reg.id

        messages.success(request, 'Profile Updated Successfully!')

        return redirect('login')  # change this to your profile page view name

    # ------------------ GET REQUEST ------------------
    return render(request, 'update_adminn.html', {
        'bb1': admin_reg,
        'um': admin_user
    })



def logout(request):
    del request.session['logg']
    auth.logout(request)
    if 'logg' in request.session:
        del request.session['logg']
        return redirect('login')
    return redirect('login')


def adminn_details(request):

    gtt = Registration.objects.filter(User_role = 'admin')
    return render(request, "adminn_details.html",{'bok':bok,'gtt':gtt,})



from django.shortcuts import render

from django.utils.timezone import now

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .decorators import logged_inn4  # your custom decorator
from collections import defaultdict
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from collections import defaultdict
from decimal import Decimal
from datetime import timedelta
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from collections import defaultdict
from decimal import Decimal
from datetime import timedelta
from django.shortcuts import render
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.db.models import Sum


from collections import defaultdict
from decimal import Decimal
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta

from collections import defaultdict
from decimal import Decimal
from datetime import timedelta
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from collections import defaultdict
from decimal import Decimal
from datetime import timedelta
from django.shortcuts import render
from django.contrib.auth.decorators import login_required



from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict
from django.utils import timezone

from django.shortcuts import render
from django.utils import timezone
from datetime import datetime, timedelta
from collections import defaultdict
from decimal import Decimal
from django.db.models import Sum
from django.contrib.auth.decorators import login_required
from .models import (
    Order, CancelledOrder, CashPayment, CashIn, CashOut,
    UPIPayment, CardPayment, CreditPayment, CreditRepayment,
    Product, Category, StaffProfile, Registration
)
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.db import transaction
from django.utils import timezone
from collections import defaultdict
from decimal import Decimal
from datetime import datetime, timedelta

from .models import (
    Product, Category, StaffProfile, Order, CancelledOrder, CashPayment,
    CashIn, CashOut, UPIPayment, CardPayment, CreditPayment, CreditRepayment,
    Wastage, WastageItem, Registration
)

@login_required
def employee_home(request):
    user = request.user
    registration = Registration.objects.filter(user=user).first()
    today = timezone.localdate()

    # ==============================
    # DATE FILTERS
    # ==============================
    selected_filter = request.GET.get("filter", "today")
    start_date_str = request.GET.get("start")
    end_date_str = request.GET.get("end")

    if selected_filter == "today":
        start = end = today
    elif selected_filter == "week":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
    elif selected_filter == "month":
        start = today.replace(day=1)
        end = today
    elif selected_filter == "year":
        start = today.replace(month=1, day=1)
        end = today
    elif selected_filter == "custom" and start_date_str and end_date_str:
        try:
            start = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            start = end = today
    else:
        start = end = today

    # ==============================
    # PRODUCT / CATEGORY / EMPLOYEE
    # ==============================
    total_products = Product.objects.filter(
        created_by=user,
        created_at__date__gte=start,
        created_at__date__lte=end
    ).count()

    total_categories = Category.objects.count()

    total_employees = (
        EmployeeOrder.objects.count()

    )
    total_supplier_order = (
        EmployeeOrderItem.objects.count()

    )

    # ==============================
    # ORDERS
    # ==============================
    filtered_orders = Order.objects.filter(
        created_by=user,
        created_at__date__gte=start,
        created_at__date__lte=end
    )

    filtered_orders_count = filtered_orders.count()

    cancelled_qs = CancelledOrder.objects.filter(
        cancelled_by=user,
        cancelled_at__date__gte=start,
        cancelled_at__date__lte=end
    )

    # ==============================
    # TOTAL SALES
    # ==============================
    total_sales = sum(order.grand_total for order in filtered_orders)

    # ==============================
    # CASH TOTALS
    # ==============================
    cash_order_total = CashPayment.objects.filter(order__in=filtered_orders).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")

    cashin_total = CashIn.objects.filter(
        user=user, payment_type="cash",
        created_at__date__gte=start,
        created_at__date__lte=end
    ).aggregate(total=Sum("unit_amount"))["total"] or Decimal("0.00")

    cashout_total = CashOut.objects.filter(
        user=user, payment_type="cash",
        created_at__date__gte=start,
        created_at__date__lte=end
    ).aggregate(total=Sum("unit_amount"))["total"] or Decimal("0.00")

    cash_total = cash_order_total + cashin_total - cashout_total

    # ==============================
    # UPI TOTALS
    # ==============================
    upi_apps = ["GPAY", "PHONEPE", "PAYTM"]
    upi_totals = {app: Decimal("0.00") for app in upi_apps}

    for p in UPIPayment.objects.filter(order__in=filtered_orders):
        app = (p.upi_app or "").upper()
        if app in upi_totals:
            upi_totals[app] += p.amount

    for p in CashIn.objects.filter(
        user=user, payment_type="upi",
        created_at__date__gte=start,
        created_at__date__lte=end
    ):
        app = (p.upi_app or "").upper()
        if app in upi_totals:
            upi_totals[app] += p.unit_amount

    for p in CashOut.objects.filter(
        user=user, payment_type="upi",
        created_at__date__gte=start,
        created_at__date__lte=end
    ):
        app = (p.upi_app or "").upper()
        if app in upi_totals:
            upi_totals[app] -= p.unit_amount

    gpay_total = upi_totals["GPAY"]
    phonepe_total = upi_totals["PHONEPE"]
    paytm_total = upi_totals["PAYTM"]
    upi_total = gpay_total + phonepe_total + paytm_total

    # ==============================
    # CARD TOTALS
    # ==============================
    card_banks = ["AXIS", "HDFC", "ICICI", "SBI"]
    card_totals = {bank: Decimal("0.00") for bank in card_banks}

    for p in CardPayment.objects.filter(order__in=filtered_orders):
        bank = (p.card_type or "").upper()
        if bank in card_totals:
            card_totals[bank] += p.amount

    for p in CashIn.objects.filter(
        user=user, payment_type="card",
        created_at__date__gte=start,
        created_at__date__lte=end
    ):
        bank = (p.card_type or "").upper()
        if bank in card_totals:
            card_totals[bank] += p.unit_amount

    for p in CashOut.objects.filter(
        user=user, payment_type="card",
        created_at__date__gte=start,
        created_at__date__lte=end
    ):
        bank = (p.card_type or "").upper()
        if bank in card_totals:
            card_totals[bank] -= p.unit_amount

    # ==============================
    # CREDIT TOTALS
    # ==============================
    credit_total = sum(
        p.amount for p in CreditPayment.objects.filter(order__in=filtered_orders)
    )

    credit_repayment_total = sum(
        p.amount for p in CreditRepayment.objects.filter(order__in=filtered_orders)
    )

    pending_total = total_sales - credit_repayment_total
    current_overall_credit = credit_total - credit_repayment_total

    # ==============================
    # WASTAGE TOTALS
    # ==============================
    wastage_qs = Wastage.objects.filter(
        created_by=user,
        manual_date__gte=start,
        manual_date__lte=end
    )
    total_wastage_entries = wastage_qs.count()
    total_wastage_items = sum(
        item.quantity for w in wastage_qs for item in w.items.all()
    )

    # ==============================
    # ORDERS TREND
    # ==============================
    active_trend = defaultdict(Decimal)
    for order in filtered_orders.order_by("created_at"):
        active_trend[order.created_at.date()] += order.grand_total

    cancelled_trend = defaultdict(Decimal)
    for c in cancelled_qs:
        cancelled_trend[c.cancelled_at.date()] += c.total_amount

    all_dates = sorted(set(list(active_trend.keys()) + list(cancelled_trend.keys())))
    orders_trend_labels = [str(d) for d in all_dates]
    orders_trend_active = [float(active_trend.get(d, 0)) for d in all_dates]
    orders_trend_cancelled = [float(cancelled_trend.get(d, 0)) for d in all_dates]

    # ==============================
    # CONTEXT
    # ==============================
    context = {
        "bok": registration,
        "selected_filter": selected_filter,
        "start_date": start,
        "end_date": end,

        "total_products": total_products,
        "total_categories": total_categories,
        "total_employees": total_employees,

        "filtered_orders_count": filtered_orders_count,
        "total_sales": float(total_sales),

        # Cash
        "cash_total": float(cash_total),
        "cashin_total": float(cashin_total),
        "cashout_total": float(cashout_total),

        # UPI
        "upi_total": float(upi_total),
        "gpay_total": float(gpay_total),
        "phonepe_total": float(phonepe_total),
        "paytm_total": float(paytm_total),

        # Cards
        "axis_total": float(card_totals["AXIS"]),
        "hdfc_total": float(card_totals["HDFC"]),
        "icici_total": float(card_totals["ICICI"]),
        "sbi_total": float(card_totals["SBI"]),

        # Credit
        "credit_total": float(credit_total),
        "pending_total": float(pending_total),
        "current_overall_credit": float(current_overall_credit),
        "credit_repayment_total": float(credit_repayment_total),

        # Wastage
        "total_wastage_entries": total_wastage_entries,
        "total_wastage_items": total_wastage_items,

        # Chart
        "orders_trend_labels": orders_trend_labels,
        "orders_trend_active": orders_trend_active,
        "orders_trend_cancelled": orders_trend_cancelled,

        "total_supplier_order":total_supplier_order,
    }

    return render(request, "employee_home.html", context)

from datetime import date, timedelta
from django.utils.timezone import now
from django.db.models import Sum, Value, DecimalField
from django.db.models.functions import Coalesce
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
@login_required
def supplier_home(request):
    bok = Registration.objects.get(id=request.session['logg'])
    # Fetch all suppliers for selection
    all_suppliers = Registration.objects.filter(User_role='employee')

    # Optional supplier filter via GET parameter
    selected_supplier_id = request.GET.get('supplier')
    if selected_supplier_id:
        selected_supplier = get_object_or_404(Registration, id=selected_supplier_id)
    else:
        selected_supplier = None  # Show all suppliers if none selected

    # Date filtering
    filter_type = request.GET.get('filter', 'today')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    today = date.today()

    # Orders queryset
    orders = SupplierOrder.objects.filter(status='completed')
    if selected_supplier:
        orders = orders.filter(created_by=selected_supplier)

    if filter_type == 'today':
        orders = orders.filter(created_at__date=today)
    elif filter_type == 'yesterday':
        orders = orders.filter(created_at__date=today - timedelta(days=1))
    elif filter_type == 'week':
        start_week = today - timedelta(days=today.weekday())
        orders = orders.filter(created_at__date__gte=start_week, created_at__date__lte=today)
    elif filter_type == 'month':
        orders = orders.filter(created_at__year=today.year, created_at__month=today.month)
    elif filter_type == 'year':
        orders = orders.filter(created_at__year=today.year)
    elif filter_type == 'custom' and start_date and end_date:
        orders = orders.filter(created_at__date__range=[start_date, end_date])

    # --- SUMMARY ---
    total_orders = orders.count()
    total_sales = orders.aggregate(total=Coalesce(Sum('total_amount'), Value(0, output_field=DecimalField())))['total']

    cash_total = orders.aggregate(total=Coalesce(Sum('cash_amount'), Value(0, output_field=DecimalField())))['total']
    credit_total = orders.aggregate(total=Coalesce(Sum('credit_due_amount'), Value(0, output_field=DecimalField())))['total']

    upi_breakdown = orders.values('upi_type').annotate(
        amount=Coalesce(Sum('upi_amount'), Value(0, output_field=DecimalField()))
    )
    card_breakdown = orders.values('card_type').annotate(
        amount=Coalesce(Sum('card_amount'), Value(0, output_field=DecimalField()))
    )

    chart_data = {
        'Cash': float(cash_total),
        'GPay': float(next((u['amount'] for u in upi_breakdown if u['upi_type'] == 'gpay'), 0)),
        'PhonePe': float(next((u['amount'] for u in upi_breakdown if u['upi_type'] == 'phonepe'), 0)),
        'Paytm': float(next((u['amount'] for u in upi_breakdown if u['upi_type'] == 'paytm'), 0)),
        'AXIS': float(next((c['amount'] for c in card_breakdown if c['card_type'] == 'axis'), 0)),
        'SBI': float(next((c['amount'] for c in card_breakdown if c['card_type'] == 'sbi'), 0)),
        'Credit': float(credit_total),
    }

    # Fetch all categories and products
    categories = CategorySupplier.objects.all()
    products = ProductSupplier.objects.all()
    if selected_supplier:
        categories = categories.filter(created_by=selected_supplier)
        products = products.filter(created_by=selected_supplier)

    context = {
        'all_suppliers': all_suppliers,
        'selected_supplier': selected_supplier,
        'total_orders': total_orders,
        'total_sales': total_sales,
        'cash_total': cash_total,
        'credit_total': credit_total,
        'upi_breakdown': upi_breakdown,
        'card_breakdown': card_breakdown,
        'chart_labels': list(chart_data.keys()),
        'chart_values': list(chart_data.values()),
        'filter_type': filter_type,
        'start_date': start_date,
        'end_date': end_date,
        'categories': categories,
        'products': products,
        'orders': orders,
        'bok':bok,
    }

    return render(request, "supplier_home.html", context)



from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Registration

@login_required
def supplier(request):
    # Get all users with User_role 'supplier'
    suppliers = Registration.objects.filter(User_role='supplier')
    
    # Pass them to the template
    context = {
        'suppliers': suppliers
    }
    return render(request, "supplier.html", context)


from django.shortcuts import render


def employeess(request):
    bok = Registration.objects.get(id=request.session['logg'])
    all_users = Registration.objects.filter(User_role='employee')
    return render(request, "employees.html", {'all_users': all_users,'bok':bok})
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.files.storage import FileSystemStorage
from django.utils.datastructures import MultiValueDictKeyError
from django.contrib.auth.models import User
from datetime import datetime

from django.contrib import messages
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.utils import timezone



def register_employee(request):

    # Logged-in admin details
    bok = Registration.objects.get(id=request.session.get('logg'))

    if request.method == 'POST':

        # ------------ Get form data ------------
        first_name = request.POST.get('first_name')
        mobile_number = request.POST.get('mobile_number')
        email = request.POST.get('email')
        psw = request.POST.get('psw')
        user_name = request.POST.get('user_name')
        employee_role = request.POST.get('employee')
        address = request.POST.get('address')
        gstin = request.POST.get('gstin')
        photo = request.FILES.get('photo')

        registration_date = timezone.localtime(timezone.now()).date()

        # ------------ Validations ------------

        if Registration.objects.filter(Email=email).exists():
            messages.error(request, 'Employee already registered')
            return render(request, 'register_employee.html', {'bok': bok})

        if User.objects.filter(username=user_name).exists():
            messages.error(request, 'Username taken. Please try another')
            return render(request, 'register_employee.html', {'bok': bok})

        # ------------ Create User ------------
        user = User.objects.create_user(username=user_name, email=email, password=psw)

        # ------------ Create Registration Entry ------------
        registration = Registration(
            First_name=first_name,
            Email=email,
            Password=psw,      # (Recommendation: remove from model)
            Mobile_Number=mobile_number,
            Registration_date=registration_date,
            User_role=employee_role,
            address=address,
            gstin=gstin,
            user=user,
        )

        # Save image if uploaded
        if photo:
            registration.Image = photo

        registration.save()

        messages.success(request, 'Employee registered successfully!')
        return redirect('register_employee')

    return render(request, 'register_employee.html', {'bok': bok})


def register_supplier(request):

    # Logged-in admin details
    bok = Registration.objects.get(id=request.session.get('logg'))

    if request.method == 'POST':

        # ------------ Get form data ------------
        first_name = request.POST.get('first_name')
        mobile_number = request.POST.get('mobile_number')
        email = request.POST.get('email')
        psw = request.POST.get('psw')
        user_name = request.POST.get('user_name')
        supplier_role = request.POST.get('supplier')
        address = request.POST.get('address')
        gstin = request.POST.get('gstin')
        photo = request.FILES.get('photo')

        registration_date = timezone.localtime(timezone.now()).date()

        # ------------ Validations ------------

        if Registration.objects.filter(Email=email).exists():
            messages.error(request, 'supplier already registered')
            return render(request, 'register_supplier.html', {'bok': bok})

        if User.objects.filter(username=user_name).exists():
            messages.error(request, 'Username taken. Please try another')
            return render(request, 'register_supplier.html', {'bok': bok})

        # ------------ Create User ------------
        user = User.objects.create_user(username=user_name, email=email, password=psw)

        # ------------ Create Registration Entry ------------
        registration = Registration(
            First_name=first_name,
            Email=email,
            Password=psw,      # (Recommendation: remove from model)
            Mobile_Number=mobile_number,
            Registration_date=registration_date,
            User_role=supplier_role,
            address=address,
            gstin=gstin,
            user=user,
        )

        # Save image if uploaded
        if photo:
            registration.Image = photo

        registration.save()

        messages.success(request, 'supplier registered successfully!')
        return redirect('register_supplier')

    return render(request, 'register_supplier.html', {'bok': bok})

def update_supplier(request):
    user_id = request.session.get('logg')
    has_new_orders = Order.objects.filter(is_new=True).exists()


    if not user_id:
        messages.error(request, "Session expired. Please login again.")
        return render(request, "login.html")

    bok = get_object_or_404(Registration, id=user_id)
    um = get_object_or_404(User, email=bok.Email)

    if request.method == 'POST':

        # Fetch form values
        f_name = request.POST.get('first_name')
        email = request.POST.get('email')
        psw = request.POST.get('psw')
        user_name = request.POST.get('user_name')
        gstin = request.POST.get('gstin')
        address = request.POST.get('address')

        # Check username already taken
        if User.objects.exclude(id=um.id).filter(username=user_name).exists():
            messages.error(request, "Username already taken. Try another.")
            return render(request, 'update_supplier.html', {'bok': bok, 'user': um})

        # Update User model
        um.username = user_name
        um.email = email
        um.password = make_password(psw)
        um.save()

        # Re-login user after password change
        user = auth.authenticate(username=user_name, password=psw)
        if user:
            auth.login(request, user)

        # Update Registration model
        bok.First_name = f_name
        bok.Email = email
        bok.Password = psw
        bok.gstin = gstin
        bok.address = address
        bok.user = um
        bok.save()

        messages.success(request, "Your profile has been updated successfully.")
        return render(request, "login.html")

    return render(request, 'update_supplier.html', {'bok': bok, 'user': um,'has_new_orders':has_new_orders,})
def del_supplier(request, id):
    bb1 = Registration.objects.get(id = id)
    User.objects.get(email = bb1.Email).delete()
    messages.success(request, 'Removed Staff Successfully')
    return redirect('suppliers')

from django.contrib import messages, auth
from django.contrib.auth.hashers import make_password
from django.shortcuts import render, get_object_or_404

from django.contrib.auth.models import User


def update_employee(request):
    user_id = request.session.get('logg')
    has_new_orders = Order.objects.filter(is_new=True).exists()


    if not user_id:
        messages.error(request, "Session expired. Please login again.")
        return render(request, "login.html")

    bok = get_object_or_404(Registration, id=user_id)
    um = get_object_or_404(User, email=bok.Email)

    if request.method == 'POST':

        # Fetch form values
        f_name = request.POST.get('first_name')
        email = request.POST.get('email')
        psw = request.POST.get('psw')
        user_name = request.POST.get('user_name')
        gstin = request.POST.get('gstin')
        address = request.POST.get('address')

        # Check username already taken
        if User.objects.exclude(id=um.id).filter(username=user_name).exists():
            messages.error(request, "Username already taken. Try another.")
            return render(request, 'update_employee.html', {'bok': bok, 'user': um})

        # Update User model
        um.username = user_name
        um.email = email
        um.password = make_password(psw)
        um.save()

        # Re-login user after password change
        user = auth.authenticate(username=user_name, password=psw)
        if user:
            auth.login(request, user)

        # Update Registration model
        bok.First_name = f_name
        bok.Email = email
        bok.Password = psw
        bok.gstin = gstin
        bok.address = address
        bok.user = um
        bok.save()

        messages.success(request, "Your profile has been updated successfully.")
        return render(request, "login.html")

    return render(request, 'update_employee.html', {'bok': bok, 'user': um,'has_new_orders':has_new_orders,})




def del_employee(request, id):
    bb1 = Registration.objects.get(id = id)
    User.objects.get(email = bb1.Email).delete()
    messages.success(request, 'Removed Staff Successfully')
    return redirect('employeess')



@login_required
def staff_list(request):
    """List all staff linked to the logged-in user"""
    # Get the logged-in user's Registration
    bok = Registration.objects.get(user=request.user)
    has_new_orders = Order.objects.filter(is_new=True).exists()


    # Get all staff linked to this registration
    staff_members = StaffProfile.objects.filter(registration=bok)

    return render(request, 'staff_list.html', {'staff_members': staff_members, 'bok': bok,'has_new_orders':has_new_orders,})










def home(request):
    categories = Category.objects.all()
    items = Product.objects.all()[:8]  # Show top 8 items
    return render(request, 'home.html', {
        'categories': categories,
        'items': items
    })




def product(request):

    return render(request, 'product.html')


@login_required
def category_list(request):
    bok = Registration.objects.get(id=request.session['logg'])
    categories_qs = Category.objects.filter(created_by=request.user)

    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        categories_qs = categories_qs.filter(name__icontains=search_query)

    # Entries per page
    per_page_options = [10, 25, 50, 100]
    per_page = request.GET.get('per_page', 10)
    try:
        per_page = int(per_page)
        if per_page not in per_page_options:
            per_page = 10
    except ValueError:
        per_page = 10

    # Pagination
    paginator = Paginator(categories_qs.order_by('name'), per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    has_new_orders = Order.objects.filter(is_new=True).exists()

    return render(request, 'category_list.html', {
        'categories': page_obj,
        'per_page': per_page,
        'per_page_options': per_page_options,
        'search_query': search_query,
        'bok': bok,
        'has_new_orders': has_new_orders,
        'paginator': paginator,
        'page_number': page_number,
    })

@login_required
def category_add(request):
    bok = Registration.objects.get(id=request.session['logg'])
    has_new_orders = Order.objects.filter( is_new=True).exists()


    """Add a new category."""
    if request.method == 'POST':
        name = request.POST.get('name')
        image = request.FILES.get('image')
        is_available = bool(request.POST.get('is_available'))  # New field

        Category.objects.create(
            name=name,
            image=image,
            is_available=is_available,
            created_by=request.user
        )
        messages.success(request, 'Category added successfully!')
        return redirect('category_list')

    return render(request, 'category_form.html',{'bok':bok,'has_new_orders':has_new_orders,})


@login_required
def category_edit(request, pk):
    bok = Registration.objects.get(id=request.session['logg'])
    """Edit an existing category."""
    category = get_object_or_404(Category, pk=pk, created_by=request.user)
    has_new_orders = Order.objects.filter( is_new=True).exists()

    if request.method == 'POST':
        category.name = request.POST.get('name')
        if request.FILES.get('image'):
            category.image = request.FILES['image']
        category.is_available = bool(request.POST.get('is_available'))
        category.save()

        messages.success(request, 'Category updated successfully!')
        return redirect('category_list')

    return render(request, 'category_form.html', {'category': category,'bok':bok})


@login_required
def category_delete(request, pk):
    """Delete a category directly via GET."""
    category = get_object_or_404(Category, pk=pk, created_by=request.user)
    category.delete()
    messages.warning(request, 'Category deleted!')
    return redirect('category_list')


# -------------------- PRODUCT CRUD --------------------





@login_required
def product_add(request):
    """Add a new product to the menu."""
    try:
        bok = Registration.objects.get(id=request.session['logg'])
    except Registration.DoesNotExist:
        messages.error(request, "User not found in session.")
        return redirect('login')

    categories = Category.objects.filter(created_by=request.user)
    has_new_orders = Order.objects.filter( is_new=True).exists()

    if request.method == 'POST':
        # Extract data from POST request
        name = request.POST.get('name')
        price = request.POST.get('price')
        stock = request.POST.get('stock') or None
        description = request.POST.get('description')
        category_id = request.POST.get('category')
        image = request.FILES.get('image')
        is_available = bool(request.POST.get('is_available'))

        # Validate required fields
        if not name or not price or not category_id:
            messages.error(request, "Please fill all required fields.")
            return redirect('product_add')

        # Convert to numeric types safely
        try:
            price_value = float(price)
            stock_value = int(stock) if stock else 0
        except ValueError:
            messages.error(request, "Invalid number format in price or stock.")
            return redirect('product_add')

        # Create product
        Product.objects.create(
            name=name,
            price=price_value,
            stock=stock_value,
            description=description,
            category_id=category_id,
            image=image,
            is_available=is_available,
            created_by=request.user
        )

        messages.success(request, "? Product added successfully!")
        return redirect('product_list')

    return render(request, 'product_form.html', {
        'categories': categories,
        'bok': bok,
        'has_new_orders':has_new_orders,
    })


@login_required
def product_edit(request, pk):
    """Edit an existing product."""
    try:
        bok = Registration.objects.get(id=request.session['logg'])
    except Registration.DoesNotExist:
        messages.error(request, "User not found in session.")
        return redirect('login')

    product = get_object_or_404(Product, pk=pk, created_by=request.user)
    categories = Category.objects.filter(created_by=request.user)

    if request.method == 'POST':
        # Extract and validate data
        name = request.POST.get('name')
        price = request.POST.get('price')
        stock = request.POST.get('stock') or None
        description = request.POST.get('description')
        category_id = request.POST.get('category')
        is_available = bool(request.POST.get('is_available'))

        if not name or not price or not category_id:
            messages.error(request, "Please fill all required fields.")
            return redirect('product_edit', pk=pk)

        # Update product
        try:
            product.name = name
            product.price = float(price)
            product.stock = int(stock) if stock else 0
        except ValueError:
            messages.error(request, "Invalid number format in price or stock.")
            return redirect('product_edit', pk=pk)

        product.description = description
        product.category_id = category_id
        product.is_available = is_available

        if request.FILES.get('image'):
            product.image = request.FILES['image']

        product.save()
        messages.success(request, "? Product updated successfully!")
        return redirect('product_list')

    return render(request, 'product_form.html', {
        'product': product,
        'categories': categories,
        'bok': bok
    })

from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required

@login_required
def product_edit_availabilty(request, pk):
    product = get_object_or_404(Product, pk=pk, created_by=request.user)

    if request.method == 'POST':
        # Checkbox handling
        product.is_available = 'is_available' in request.POST
        product.save()

        messages.success(request, "? Product availability updated successfully!")

        # ? Stay on the same page
        return redirect(request.META.get('HTTP_REFERER', 'product_list'))


@login_required
def product_delete(request, pk):
    """Delete a product."""
    product = get_object_or_404(Product, pk=pk, created_by=request.user)
    product.delete()
    messages.warning(request, "Product deleted!")
    return redirect('product_list')


from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages


from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .decorators import logged_inn4  # your custom decorator
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages



from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

import json
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages

import json
from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from decimal import Decimal
import json


# -----------------------------
# POS Page View
# -----------------------------
import json
from decimal import Decimal
from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import  Category, Product, GSTSetting
# -----------------------------
# POS View
# -----------------------------
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from decimal import Decimal
import json

from decimal import Decimal
import json
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone


from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth.decorators import login_required
import json


from decimal import Decimal
import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.utils import timezone



import json
from decimal import Decimal
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django.contrib.auth.decorators import login_required



from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from decimal import Decimal
import json



import json
from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth.decorators import login_required

from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from decimal import Decimal
import json

from decimal import Decimal
import json
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse


import json
from django.views.decorators.csrf import csrf_exempt
from decimal import Decimal, ROUND_HALF_UP
from django.http import JsonResponse
from django.shortcuts import get_object_or_404

from django.utils import timezone
from decimal import Decimal, ROUND_HALF_UP
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Max
import json


from decimal import Decimal, ROUND_HALF_UP
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from django.db.models import Max
from django.utils import timezone
from decimal import Decimal, ROUND_HALF_UP
import json
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.db.models import Max
from django.utils import timezone


from decimal import Decimal, ROUND_HALF_UP
import json
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.db.models import Max
from django.utils import timezone

import json
from decimal import Decimal, ROUND_HALF_UP
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Max
# views.py
import json
from decimal import Decimal
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.db.models import Max, Q
from django.utils import timezone



# ---------------- Customer Search API ----------------
def customer_search_api(request):
    query = request.GET.get('q', '').strip()
    results = []

    if query:
        customers = Customer.objects.filter(
            Q(name__icontains=query) | Q(contact__icontains=query)
        )[:10]

        for c in customers:
            results.append({
                'id': c.id,
                'name': c.name,
                'contact': c.contact,
                'email': c.email,
            })

    return JsonResponse(results, safe=False)# ---------------- Submit Order API ----------------
from decimal import Decimal
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.db.models import Max

import json
from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Max
# ------------------- Submit New Order -------------------
from decimal import Decimal
import json
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Max


from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
import json

# models assumed to be imported: Customer, Order, OrderItem, Product, GSTSetting,
# CashPayment, UPIPayment, CardPayment, CreditPayment, CreditAccount
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.db.models import Max
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from decimal import Decimal
from django.db import transaction
from django.db.models import Max
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
import json


# -------------------------------
# Helper to safely quantize decimals
# -------------------------------
def q(value):
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except:
        return Decimal("0.00")

# -------------------------------
# Submit Order
# -------------------------------
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from django.http import JsonResponse
from decimal import Decimal
import json
from django.utils import timezone
from django.db.models import Max
from decimal import Decimal
from django.db import transaction
from django.db.models import Max
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required



from decimal import Decimal
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Max
import json
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.db import transaction
from django.utils import timezone
from decimal import Decimal
import json
from django.db.models import Max

from django.db import transaction
from django.db.models import Max
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from decimal import Decimal
from django.utils import timezone
import json
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from django.db.models import Max
from django.http import JsonResponse
from django.utils import timezone
from decimal import Decimal
import json


from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from decimal import Decimal
import json
from django.db.models import Max

@login_required
@csrf_exempt
def submit_order(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request method"})

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"success": False, "error": "Invalid JSON"})

    try:
        with transaction.atomic():
            user = request.user

            # -------------------------------
            # CUSTOMER
            # -------------------------------
            customer_info = data.get("customer", {})
            payments_list = data.get("payments", [])
            credit_payment_present = any(p.get("method", "").upper() == "CREDIT" for p in payments_list)

            # If credit payment exists, customer name and phone are mandatory
            if credit_payment_present:
                if not customer_info.get("name") or not customer_info.get("contact"):
                    return JsonResponse({"success": False, "error": "Customer name and contact are required for credit orders."})

            if customer_info:
                customer, _ = Customer.objects.get_or_create(
                    name=customer_info.get("name", "Walk-in"),
                    defaults={
                        "contact": customer_info.get("contact"),
                        "address": customer_info.get("address", "")
                    }
                )
            else:
                customer = None

            # -------------------------------
            # CREATE ORDER
            # -------------------------------
            order = Order.objects.create(
                created_by=user,
                customer=customer,
                gst_enabled=bool(data.get("gst", False)),
                discount=Decimal(data.get("discount", 0)),
                service_charge=Decimal(data.get("service_charge", 0)),
                round_off=Decimal(data.get("round_off", 0))
            )

            # -------------------------------
            # TOKEN NO (daily incremental)
            # -------------------------------
            today = timezone.localtime().date()
            last_token = Order.objects.filter(
                created_by=user, created_at__date=today
            ).aggregate(Max("token_no"))["token_no__max"] or 0
            order.token_no = last_token + 1
            order.save()

            # -------------------------------
            # ORDER ITEMS
            # -------------------------------
            for item in data.get("cart", []):
                product = Product.objects.filter(id=item.get("id")).first()
                qty = int(item.get("qty", 0))
                if not product or qty <= 0:
                    continue
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=qty,
                    price=Decimal(item.get("price", 0))
                )

            # -------------------------------
            # CALCULATE GST
            # -------------------------------
            subtotal = order.subtotal
            gst_setting = GSTSetting.objects.first()
            gst_percentage = Decimal(gst_setting.gst_percentage) if (order.gst_enabled and gst_setting) else Decimal("0.00")
            gst_amount = (subtotal * gst_percentage / 100).quantize(Decimal('0.01'))
            order.sgst_amount = (gst_amount / 2).quantize(Decimal('0.01'))
            order.cgst_amount = (gst_amount / 2).quantize(Decimal('0.01'))
            order.save()

            # -------------------------------
            # HANDLE PAYMENTS
            # -------------------------------
            total_paid = Decimal("0.00")

            for p in payments_list:
                method = p.get("method", "").upper()
                amount = Decimal(p.get("amount", 0))
                if amount <= 0:
                    continue

                total_paid += amount

                if method == "CASH":
                    CashPayment.objects.create(order=order, amount=amount)
                elif method == "CREDIT":
                    credit_account_id = p.get("credit_account_id")
                    credit_account = CreditAccount.objects.filter(id=credit_account_id).first() if credit_account_id else None
                    CreditPayment.objects.create(order=order, amount=amount, credit_account=credit_account)
                elif method == "CARD":
                    CardPayment.objects.create(order=order, card_type=p.get("card_type", "CARD"), amount=amount)
                elif method == "UPI":
                    upi_app = p.get("upi_app", "GPAY").upper()
                    UPIPayment.objects.create(order=order, upi_app=upi_app, amount=amount)
                elif method in ["GPAY", "PHONEPE", "PAYTM"]:
                    UPIPayment.objects.create(order=order, upi_app=method, amount=amount)
                elif method in ["AXIS", "HDFC", "ICICI", "SBI"]:
                    CardPayment.objects.create(order=order, card_type=method, amount=amount)

            # -------------------------------
            # HANDLE REMAINING BALANCE
            # -------------------------------
            remaining_amount = max(order.grand_total - total_paid, Decimal("0.00"))
            order.pending_amount = remaining_amount
            order.payment_method = "SPLIT" if remaining_amount > 0 else "FULL"
            order.save()

            # -------------------------------
            # SAVE PENDING PAYMENT JSON
            # -------------------------------
            if remaining_amount > 0:
                pending_data = {
                    "payments": payments_list,
                    "total_paid": float(total_paid),
                    "remaining_amount": float(remaining_amount)
                }
                PendingPayment.objects.update_or_create(
                    order=order,
                    defaults={
                        "payments": pending_data["payments"],
                        "total_amount": pending_data["total_paid"]
                    }
                )

            # -------------------------------
            # RETURN RESPONSE
            # -------------------------------
            return JsonResponse({
                "success": True,
                "order_id": order.id,
                "token_no": order.token_no,
                "pending_amount": str(order.pending_amount)
            })

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})



@csrf_exempt
def save_split_payment(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request"}, status=400)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    order_id = data.get("order_id")
    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return JsonResponse({"error": "Order not found"}, status=404)

    # Remove old split payments
    order.split_payments.all().delete()

    payments_list = data.get("payments", [])
    payment_kwargs = {
        "cash_amount": Decimal("0.00"),
        "credit_amount": Decimal("0.00"),
        "gpay_amount": Decimal("0.00"),
        "phonepe_amount": Decimal("0.00"),
        "paytm_amount": Decimal("0.00"),
        "axis_amount": Decimal("0.00"),
        "hdfc_amount": Decimal("0.00"),
        "icici_amount": Decimal("0.00"),
        "sbi_amount": Decimal("0.00"),
    }

    total_paid = Decimal("0.00")
    for p in payments_list:
        method = p.get("method", "").upper()
        amount = Decimal(p.get("amount", 0))
        if amount <= 0:
            continue
        total_paid += amount

        if method == "CASH":
            payment_kwargs["cash_amount"] += amount
        elif method == "CREDIT":
            payment_kwargs["credit_amount"] += amount
        elif method == "CARD":
            payment_kwargs["axis_amount"] += amount
        elif method == "UPI":
            upi_app = p.get("upi_app", "").upper()
            if upi_app == "GPAY":
                payment_kwargs["gpay_amount"] += amount
            elif upi_app == "PHONEPE":
                payment_kwargs["phonepe_amount"] += amount
            elif upi_app == "PAYTM":
                payment_kwargs["paytm_amount"] += amount
            else:
                payment_kwargs["gpay_amount"] += amount
        elif method == "GPAY":
            payment_kwargs["gpay_amount"] += amount
        elif method == "PHONEPE":
            payment_kwargs["phonepe_amount"] += amount
        elif method == "PAYTM":
            payment_kwargs["paytm_amount"] += amount
        elif method == "AXIS":
            payment_kwargs["axis_amount"] += amount
        elif method == "HDFC":
            payment_kwargs["hdfc_amount"] += amount
        elif method == "ICICI":
            payment_kwargs["icici_amount"] += amount
        elif method == "SBI":
            payment_kwargs["sbi_amount"] += amount

    payment_kwargs["remaining_amount"] = max(order.grand_total - total_paid, Decimal("0.00"))

    sp = SplitPayment.objects.create(order=order, **payment_kwargs)

    order.payment_method = "SPLIT" if total_paid != order.grand_total else "FULL"
    order.pending_amount = max(order.grand_total - total_paid, Decimal("0.00"))
    order.save()

    return JsonResponse({"success": True, "split_payment_id": sp.id})


def get_pending_payments_for_order(request, order_id):
    try:
        sp = SplitPayment.objects.filter(order_id=order_id).first()
        if not sp:
            return JsonResponse({"success": True, "payments": {}})

        data = {
            "cash_amount": float(sp.cash_amount),
            "credit_amount": float(sp.credit_amount),
            "gpay_amount": float(sp.gpay_amount),
            "phonepe_amount": float(sp.phonepe_amount),
            "paytm_amount": float(sp.paytm_amount),
            "axis_amount": float(sp.axis_amount),
            "hdfc_amount": float(sp.hdfc_amount),
            "icici_amount": float(sp.icici_amount),
            "sbi_amount": float(sp.sbi_amount),
            "remaining_amount": float(sp.remaining_amount),
        }
        return JsonResponse({"success": True, "payments": data})

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})



from django.db.models import Prefetch

# -------------------------------
# Save Split Payment separately (optional)
# -------------------------------
@csrf_exempt
def save_pending_payment(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request method"})

    try:
        data = json.loads(request.body)
        order_id = data.get("order_id")
        payments = data.get("payments", [])
    except Exception as e:
        return JsonResponse({"success": False, "error": f"Invalid JSON: {str(e)}"})

    if not order_id:
        return JsonResponse({"success": False, "error": "Missing order_id"})

    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return JsonResponse({"success": False, "error": "Order not found"})

    # Delete previous split payments
    order.split_payments.all().delete()

    total_paid = Decimal("0.00")
    for p in payments:
        method = p.get("method")
        amount = q(p.get("amount", 0))
        extra_data = p.get("extra_data", {})

        SplitPayment.objects.create(
            order=order,
            method=method,
            amount=amount,
            remaining_amount=max(order.grand_total - total_paid - amount, Decimal("0.00")),
            extra_data=extra_data
        )
        total_paid += amount

    # Update order pending amount
    order.pending_amount = max(order.grand_total - total_paid, Decimal("0.00"))
    order.payment_method = "SPLIT" if len(payments) > 1 else (payments[0].get("method") if payments else "CASH")
    order.save()

    return JsonResponse({"success": True, "pending_amount": str(order.pending_amount)})



import json
from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required

import json
from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required

# --------------------------------
# POS VIEW (FULLY FIXED + COMPLETE VALUES)
# --------------------------------



@login_required
def pos_view(request, order_id=None):
    user = request.user

    # ---------------- USER SESSION ----------------
    bok = get_object_or_404(Registration, id=request.session.get("logg"))

    # ---------------- BASIC DATA ----------------
    categories = Category.objects.filter(created_by=user)
    products = Product.objects.filter(created_by=user)
    gst_setting = GSTSetting.objects.first()
    credit_accounts = Customer.objects.all()

    has_new_orders = Order.objects.filter(created_by=user, is_new=True).exists()

    # ---------------- ORDER DATA CONTAINER ----------------
    order_data = None
    order = None

    # ---------------- LOAD EXISTING ORDER ----------------
    # if order_id:
    #     order = get_object_or_404(Order, id=order_id, created_by=user)
    if order_id:
        order = get_object_or_404(
            Order,
            id=order_id,
            created_by=user,
            is_active=True  # ? IMPORTANT
        )
        # === CART ITEMS ===
        cart = []
        for item in order.items.all():
            cart.append({
                "id": item.product.id,
                "name": item.product.name,
                "price": float(item.price),
                "qty": item.quantity,
                "subtotal": float(item.subtotal),
                "stock": item.product.stock,
                "hsn": item.product.hsn_code if hasattr(item.product, "hsn_code") else "",
                "tax_rate": float(item.product.tax_rate) if hasattr(item.product, "tax_rate") else 0,
            })

        # === PAYMENTS ===
        payments = []
        for p in order.all_payments():

            # CASH
            if isinstance(p, CashPayment):
                payments.append({
                    "method": "CASH",
                    "amount": float(p.amount),
                    "is_partial": getattr(p, "is_partial", False)
                })

            # CARD
            elif isinstance(p, CardPayment):
                payments.append({
                    "method": "CARD",
                    "amount": float(p.amount),
                    "card_type": p.card_type,
                })

            # UPI
            elif isinstance(p, UPIPayment):
                payments.append({
                    "method": "UPI",
                    "amount": float(p.amount),
                    "upi_app": p.upi_app,
                })

            # CREDIT
            elif isinstance(p, CreditPayment):
                payments.append({
                    "method": "CREDIT",
                    "amount": float(p.amount),
                    "credit_account_id": p.credit_account.id if p.credit_account else None,
                    "credit_name": p.credit_account.customer.name if p.credit_account else "",
                    "is_partial": getattr(p, "is_partial", False)
                })

        # === FINAL ORDER DATA ===
        order_data = {
            "id": order.id,
            "token_no": order.token_no,

            # CUSTOMER INFO (FULL)
            "customer": {
                "id": order.customer.id if order.customer else None,
                "name": order.customer.name if order.customer else "Walk-in",
                "contact": order.customer.contact if order.customer else "",
                "email": order.customer.email if order.customer else "",
                "address": order.customer.address if order.customer else "",
            },

            # CART + AMOUNTS
            "cart": cart,
            "subtotal": float(order.subtotal),
            "discount": float(order.discount),
            "service_charge": float(order.service_charge),
            "round_off": float(order.round_off),

            # GST
            "gst_enabled": order.gst_enabled,
            "sgst": float(order.sgst_amount),
            "cgst": float(order.cgst_amount),
            "gst_percentage": float(gst_setting.gst_percentage) if gst_setting else 0,
            "gst_total": float(order.sgst_amount + order.cgst_amount),

            # TOTALS
            "total": float(order.grand_total),
            "pending_amount": float(order.pending_amount),
            "payment_method": order.payment_method,

            # PAYMENTS
            "payments": payments,
        }

    # ---------------- DAILY BALANCE ----------------

    # ---------------- CONTEXT ----------------
    context = {
        "order": order,
        "categories": categories,
        "products": products,
        "credit_accounts": credit_accounts,
        "gst_setting": gst_setting,
        "bok": bok,
        "has_new_orders": has_new_orders,
        "order_data": json.dumps(order_data) if order_data else None,

    }

    return render(request, "pos_view.html", context)




# ------------------------------- Card Payment Model -------------------------------




from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone
import json
from decimal import Decimal, ROUND_HALF_UP
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Max
import json
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from decimal import Decimal, ROUND_HALF_UP
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import json

from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from decimal import Decimal, ROUND_HALF_UP
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import json
from decimal import Decimal, ROUND_HALF_UP
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.utils import timezone
import json




from decimal import Decimal, ROUND_HALF_UP
from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required

@login_required
def print_bill(request, order_id):
    """
    Render the bill template for display or direct printing.
    """

    # Fetch logged-in user details
    bok = get_object_or_404(Registration, id=request.session.get('logg'))

    # Fetch the order with related items and payments
    order = get_object_or_404(
        Order.objects.prefetch_related(
            'items__product',
            'cash_payments',
            'upi_payments',
            'card_payments',
            'credit_payments'
        ),
        id=order_id
    )

    # GST calculations
    gst_enabled = order.gst_enabled
    gst_percentage = getattr(order, 'gst_percentage', Decimal('0.00'))  # fallback if not set
    if gst_enabled and gst_percentage > 0:
        gst_amount = ((order.subtotal * gst_percentage / 100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        cgst_amount = (gst_amount / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        sgst_amount = (gst_amount / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    else:
        gst_amount = cgst_amount = sgst_amount = Decimal("0.00")

    # Financials
    service_charge = order.service_charge
    discount = order.discount
    round_off = order.round_off
    subtotal = order.subtotal
    grand_total = order.subtotal + service_charge - discount + round_off + cgst_amount + sgst_amount

    # Payments breakdown
    payments = {
        "cash": sum(p.amount for p in order.cash_payments.all()),
        "upi": sum(p.amount for p in order.upi_payments.all()),
        "card": sum(p.amount for p in order.card_payments.all()),
        "credit": sum(p.amount for p in order.credit_payments.all()),
    }

    total_paid = sum(payments.values())
    pending_amount = max(grand_total - total_paid, Decimal("0.00"))

    context = {
        "order": order,
        "bok": bok,
        "gst_enabled": gst_enabled,
        "gst_percentage": float(gst_percentage),
        "gst_amount": gst_amount,
        "cgst_amount": cgst_amount,
        "sgst_amount": sgst_amount,
        "cgst_percent": float(gst_percentage / 2),
        "sgst_percent": float(gst_percentage / 2),
        "subtotal": subtotal,
        "service_charge": service_charge,
        "discount": discount,
        "round_off": round_off,
        "grand_total": grand_total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "payments": payments,
        "total_paid": total_paid,
        "pending_amount": pending_amount,
    }

    return render(request, "print_bill.html", context)

def search_customer(request):
    query = request.GET.get('q', '').strip()
    results = []
    if query:
        customers = Customer.objects.filter(
            name__icontains=query
        ) | Customer.objects.filter(
            contact__icontains=query
        )
        for c in customers:
            results.append({
                'id': c.id,
                'name': c.name,
                'contact': c.contact,
                'email': c.email or ''
            })
    return JsonResponse({'results': results})


from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from decimal import Decimal

from django.contrib.auth.models import User
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required


from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib.auth.models import User

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404

# @login_required
# def all_orders_page(request):

#     users = Registration.objects.all()
#     return render(request, 'all_orders.html', {'users': users})
# @login_required
# def user_orders_page(request, reg_id):
#     registration = get_object_or_404(Registration, pk=reg_id)


#     staff_usernames = StaffProfile.objects.filter(registration=registration).values_list('username', flat=True)
#     usernames_to_include = list(staff_usernames)
#     if registration.user:
#         usernames_to_include.append(registration.user.username)

#     orders = Order.objects.filter(created_by__username__in=usernames_to_include).order_by('-created_at')

#     return render(request, 'order_details.html', {'registration': registration, 'orders': orders})

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Sum
from datetime import datetime, timedelta

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Sum
from datetime import datetime, timedelta

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Sum

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Sum, Q
from datetime import datetime, timedelta
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum, F, ExpressionWrapper, DecimalField
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from decimal import Decimal


@login_required
def all_orders_page(request):
    orders = Order.objects.all().order_by('-created_at')

    # --- Search ---
    search_query = request.GET.get('search', '').strip()
    if search_query:
        if search_query.isdigit():
            orders = orders.filter(id=int(search_query))
        else:
            orders = orders.filter(
                Q(created_by__username__icontains=search_query) |
                Q(staff__name__icontains=search_query) |
                Q(token_no__icontains=search_query)
            )

    # --- Payment Method Filter ---
    method = request.GET.get('method', '').strip()
    if method:
        method_map = {'cash': 'CASH', 'card': 'CARD', 'upi': 'UPI'}
        mapped_method = method_map.get(method.lower(), method.upper())
        orders = orders.filter(payment_method=mapped_method)

    # --- UPI App Filter ---
    upi_app = request.GET.get('upi_app', '').strip()
    if upi_app:
        upi_map = {'phonepe': 'PHONEPE', 'paytm': 'PAYTM', 'gpay': 'GPAY'}
        mapped_upi = upi_map.get(upi_app.lower(), upi_app.upper())
        orders = orders.filter(upi_payments__upi_app=mapped_upi)

    # --- Date Filters ---
    date_filter = request.GET.get('date_filter', 'all')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    today = datetime.today().date()

    if date_filter == 'today':
        orders = orders.filter(created_at__date=today)
    elif date_filter == 'weekly':
        week_start = today - timedelta(days=today.weekday())
        orders = orders.filter(created_at__date__gte=week_start)
    elif date_filter == 'monthly':
        orders = orders.filter(created_at__year=today.year, created_at__month=today.month)
    elif date_filter == 'yearly':
        orders = orders.filter(created_at__year=today.year)
    elif date_filter == 'custom' and start_date and end_date:
        orders = orders.filter(created_at__date__range=[start_date, end_date])

    # --- Totals (manually) ---
    total_discount = orders.aggregate(total=Sum('discount'))['total'] or Decimal('0.00')
    total_service = orders.aggregate(total=Sum('service_charge'))['total'] or Decimal('0.00')
    total_roundoff = orders.aggregate(total=Sum('round_off'))['total'] or Decimal('0.00')
    total_sgst = orders.aggregate(total=Sum('sgst_amount'))['total'] or Decimal('0.00')
    total_cgst = orders.aggregate(total=Sum('cgst_amount'))['total'] or Decimal('0.00')

    total_cash = orders.aggregate(total=Sum('cash_payments__amount'))['total'] or Decimal('0.00')
    total_upi = orders.aggregate(total=Sum('upi_payments__amount'))['total'] or Decimal('0.00')
    total_card = orders.aggregate(total=Sum('card_payments__amount'))['total'] or Decimal('0.00')
    total_credit = orders.aggregate(total=Sum('credit_payments__amount'))['total'] or Decimal('0.00')

    total_paid = total_cash + total_upi + total_card + total_credit

    totals = {
        'total_discount': total_discount,
        'total_service': total_service,
        'total_roundoff': total_roundoff,
        'total_sgst': total_sgst,
        'total_cgst': total_cgst,
        'total_paid': total_paid,
    }

    # --- Pagination ---
    paginator = Paginator(orders, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'orders': page_obj,
        'page_obj': page_obj,
        'totals': totals,
        'search': search_query,
        'method': method,
        'upi_app': upi_app,
        'date_filter': date_filter,
        'start_date': start_date,
        'end_date': end_date,
    }

    return render(request, 'all_orders.html', context)


@login_required
def delete_order(request, order_id):
    """
    Delete an order dynamically via AJAX.
    """
    order = get_object_or_404(Order, pk=order_id)
    
    if request.method == "POST":
        order.delete()
        return JsonResponse({'id': order_id})
    
    return JsonResponse({'error': 'Invalid request'}, status=400)
@login_required
def edit_order_item(request, item_id):
    item = get_object_or_404(OrderItem, pk=item_id)
    
    if request.method == "POST":
        item.quantity = request.POST.get('quantity', item.quantity)
        item.price = request.POST.get('price', item.price)
        item.save()
        
        return JsonResponse({
            'id': item.id,
            'product': item.product.name if item.product else '',
            'quantity': item.quantity,
            'price': str(item.price),
            'subtotal': str(item.subtotal),
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)
@login_required
def delete_order_item(request, item_id):
    item = get_object_or_404(OrderItem, pk=item_id)
    
    if request.method == "POST":
        item.delete()
        return JsonResponse({'id': item_id})
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


from django.shortcuts import render

from django.contrib.auth.decorators import login_required


from decimal import Decimal
import json
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404

from decimal import Decimal
import json
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404



from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import GSTSetting

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import GSTSetting

@login_required
def gst_settings_view(request):
    bok = get_object_or_404(Registration, id=request.session.get('logg'))
    has_new_orders = Order.objects.filter( is_new=True).exists()


    """View and update GST settings for the logged-in user."""
    gst_setting, created = GSTSetting.objects.get_or_create(user=request.user)

    if request.method == "POST":
        is_enabled = request.POST.get('is_enabled') == 'on'
        gst_percentage = request.POST.get('gst_percentage') or gst_setting.gst_percentage

        gst_setting.is_enabled = is_enabled
        gst_setting.gst_percentage = gst_percentage
        gst_setting.save()

        messages.success(request, "GST settings updated successfully!")
        return redirect('gst_settings')

    context = {'gst_setting': gst_setting,'bok':bok,'has_new_orders':has_new_orders,}
    return render(request, 'gst_settings.html', context)

from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required





from django.db.models import Q
from datetime import datetime, timedelta
from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from datetime import datetime, timedelta
from decimal import Decimal

from decimal import Decimal
from datetime import datetime, timedelta
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q


from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal


@login_required
def order_details_view(request, order_id):
    """
    Full order details for popup.
    Fully compatible with submit_order().
    """
    user = request.user

    order = get_object_or_404(
        Order.objects.prefetch_related(
            "items__product",
            "cash_payments",
            "upi_payments",
            "card_payments",
            "credit_payments__repayments"
        ),
        id=order_id,
        created_by=user
    )

    gst_setting = GSTSetting.objects.filter(user=user).first()
    gst_enabled = gst_setting.is_enabled if gst_setting else False
    gst_percentage = (
        Decimal(gst_setting.gst_percentage) if gst_enabled else Decimal("0.00")
    )

    created_local = timezone.localtime(order.created_at)

    paid_amount = order.total_paid
    pending_amount = order.calculated_pending

    data = {
        "id": order.id,
        "created_at": created_local.strftime("%d %b %Y � %I:%M %p"),

        "items": [
            {
                "product_name": item.product.name if item.product else "Unknown",
                "quantity": item.quantity,
                "price": float(item.price),
                "subtotal": float(item.subtotal),
            }
            for item in order.items.all()
        ],

        # Price breakdown
        "subtotal": float(order.subtotal),
        "service_charge": float(order.service_charge),
        "discount": float(order.discount),
        "round_off": float(order.round_off),
        "cgst_amount": float(order.cgst_amount),
        "sgst_amount": float(order.sgst_amount),
        "grand_total": float(order.grand_total),

        # Payment summary
        "paid_amount": float(paid_amount),
        "pending_amount": float(pending_amount),
        "payment_cleared": pending_amount <= 0,
        "payment_method": order.payment_method,

        # Meta
        "staff": getattr(order.staff, "name", "N/A"),
        "customer": getattr(order.customer, "name", "N/A"),
        "token_no": order.token_no,
        "is_new": order.is_new,

        # Payment types
        "cash_payments": [
            {
                "amount": float(p.amount),
                "created_at": timezone.localtime(p.created_at).strftime("%d %b %Y %I:%M %p")
            }
            for p in order.cash_payments.all()
        ],

        "upi_payments": [
            {
                "upi_app": p.upi_app,
                "amount": float(p.amount),
                "created_at": timezone.localtime(p.created_at).strftime("%d %b %Y %I:%M %p")
            }
            for p in order.upi_payments.all()
        ],

        "card_payments": [
            {
                "card_type": p.card_type,
                "amount": float(p.amount),
                "created_at": timezone.localtime(p.created_at).strftime("%d %b %Y %I:%M %p")
            }
            for p in order.card_payments.all()
        ],

        "credit_payments": [
            {
                "amount": float(cp.amount),
                "is_partial": cp.is_partial,
                "remaining": float(cp.remaining_amount),
                "created_at": timezone.localtime(cp.created_at).strftime("%d %b %Y %I:%M %p"),

                "repayments": [
                    {
                        "amount": float(r.amount),
                        "method": r.repayment_method,
                        "upi_app": r.upi_app,
                        "card_type": r.card_type,
                        "created_at": timezone.localtime(r.created_at).strftime("%d %b %Y %I:%M %p")
                    }
                    for r in cp.repayments.all()
                ]
            }
            for cp in order.credit_payments.all()
        ],
    }

    return JsonResponse(data)


from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def order_picked(request, order_id):
    if request.method == "POST":
        order = get_object_or_404(Order, id=order_id)
        order.is_new = False
        order.save()
        return JsonResponse({"success": True})
    return JsonResponse({"success": False, "error": "Invalid method"})
from django.http import JsonResponse
from django.utils import timezone
from django.http import JsonResponse

def fetch_new_orders(request):
    user = request.user
    last_order_id = int(request.GET.get("last_order_id", 0))
    orders = Order.objects.filter(created_by=user, id__gt=last_order_id).order_by("id")

    orders_list = [
        {
            "id": order.id,
            "created_at": order.created_at.strftime("%d %b %Y %I:%M %p"),
            "subtotal": float(order.subtotal),
            "grand_total": float(order.grand_total),
        }
        for order in orders
    ]
    return JsonResponse({"orders": orders_list})



# -----------------------------
# Delete Order
# -----------------------------

@login_required
def delete_order(request, order_id):
    """Delete an order and its related items."""
    if request.method == 'POST':
        try:
            order = Order.objects.get(id=order_id)
            order.delete()
            return JsonResponse({'success': True, 'message': 'Order deleted successfully.'})
        except Order.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Order not found.'})
    return JsonResponse({'success': False, 'error': 'Invalid request method.'})

from decimal import Decimal, ROUND_HALF_UP
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required

from decimal import Decimal, ROUND_HALF_UP
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
@login_required
def print_order(request, order_id):
    """
    Render the order template for display or direct printing.
    """

    # Fetch logged-in user details
    bok = get_object_or_404(Registration, id=request.session.get('logg'))

    # Fetch the order with related items and payments
    order = get_object_or_404(
        Order.objects.prefetch_related(
            'items__product',
            'cash_payments',
            'upi_payments',
            'card_payments',
            'credit_payments'
        ),
        id=order_id
    )

    # GST settings
    gst_setting = GSTSetting.objects.first()
    gst_enabled = bool(gst_setting and gst_setting.is_enabled)
    gst_percentage = Decimal(str(gst_setting.gst_percentage)) if gst_setting else Decimal("0.00")

    # Subtotal
    subtotal = order.subtotal or Decimal("0.00")

    # GST calculation
    if gst_enabled and gst_percentage > 0:
        gst_amount = (subtotal * gst_percentage / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        cgst_amount = (gst_amount / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        sgst_amount = (gst_amount / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    else:
        gst_amount = cgst_amount = sgst_amount = Decimal("0.00")

    # Charges
    service_charge = order.service_charge or Decimal("0.00")
    discount = order.discount or Decimal("0.00")
    round_off = order.round_off or Decimal("0.00")

    # Grand total
    grand_total = (subtotal + service_charge - discount + round_off + cgst_amount + sgst_amount).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    # Payments breakdown
    payments = {
        "cash": sum(p.amount for p in order.cash_payments.all()),
        "upi": sum(p.amount for p in order.upi_payments.all()),
        "card": sum(p.amount for p in order.card_payments.all()),
        "credit": sum(p.amount for p in order.credit_payments.all()),
    }

    total_paid = sum(payments.values())
    pending_amount = max(grand_total - total_paid, Decimal("0.00"))

    context = {
        "order": order,
        "bok": bok,
        "gst_enabled": gst_enabled,
        "gst_percentage": float(gst_percentage),
        "gst_amount": gst_amount,
        "cgst_amount": cgst_amount,
        "sgst_amount": sgst_amount,
        "cgst_percent": float(gst_percentage / 2),
        "sgst_percent": float(gst_percentage / 2),
        "subtotal": subtotal,
        "service_charge": service_charge,
        "discount": discount,
        "round_off": round_off,
        "grand_total": grand_total,
        "payments": payments,
        "total_paid": total_paid,
        "pending_amount": pending_amount,
    }

    return render(request, "print_order.html", context)



# views.py
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import check_password
from .models import StaffProfile
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import StaffProfile
from django.contrib.auth.hashers import check_password
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import check_password
from .models import StaffProfile

def staff_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        if not username or not password:
            messages.error(request, "Please enter both username and password.")
            return render(request, "staff_login.html")

        try:
            staff = StaffProfile.objects.get(username=username)
        except StaffProfile.DoesNotExist:
            messages.error(request, "Invalid username or password.")
            return render(request, "staff_login.html")

        if check_password(password, staff.password):
            request.session['staff_id'] = staff.id

            return redirect("staff_pos")
        else:
            messages.error(request, "Invalid username or password.")
            return render(request, "staff_login.html")

    return render(request, "staff_login.html")



from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.files.storage import FileSystemStorage
from django.contrib.auth.hashers import make_password
from django.contrib.auth.decorators import login_required


# Decorator to ensure only staff can access certain views
def logged_in_staff(function):
    def _function(request, *args, **kwargs):
        staff_id = request.session.get('staff_id')
        if not staff_id:
            messages.warning(request, "Please login as Staff")
            return redirect('staff_login')
        try:
            staff = StaffProfile.objects.get(id=staff_id)
            if staff.role != 'staff':
                messages.warning(request, "You do not have permission to access this page.")
                return redirect('home')
        except StaffProfile.DoesNotExist:
            messages.warning(request, "Staff not found. Please login again.")
            return redirect('staff_login')
        return function(request, *args, **kwargs)
    return _function


from django.shortcuts import redirect

@logged_in_staff
def staff_dashboard(request):
    staff_id = request.session.get('staff_id')
    if not staff_id:
        # redirect if staff is not logged in
        return redirect('staff_login')

    try:
        staff = StaffProfile.objects.get(id=staff_id)
    except StaffProfile.DoesNotExist:
        # If somehow staff was deleted
        return redirect('staff_login')

    return render(request, "staff_dashboard.html", {"staff": staff})


from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.core.files.storage import FileSystemStorage
from django.shortcuts import render, redirect, get_object_or_404

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.contrib.auth.decorators import login_required
from .models import StaffProfile, Registration

# -----------------------------
# Register Staff
# -----------------------------
@login_required
def register_staff(request):
    # Get the logged-in user's Registration account
    bok = get_object_or_404(Registration, id=request.session.get('logg'))

    if request.method == 'POST':
        name = request.POST.get('name')
        username = request.POST.get('user_name')
        password = request.POST.get('psw')
        # phone_number = request.POST.get('mobile_number')
        role = 'staff'

        # Check if username already exists
        if StaffProfile.objects.filter(username=username).exists():
            messages.error(request, "Username already exists. Please choose another.")
            return render(request, 'register_staff.html', {'bok': bok})

        # Handle image upload
        photo = request.FILES.get('photo')

        # Create staff profile
        staff = StaffProfile(
            registration=bok,
            name=name,
            username=username,
            password=make_password(password),
            # phone_number=phone_number,
            role=role
        )

        if photo:
            staff.image = photo  # Assign UploadedFile directly

        staff.save()
        messages.success(request, "Staff registered successfully")
        return redirect('staff_list')

    return render(request, 'register_staff.html', {'bok': bok})

# -----------------------------
# Update Staff
# -----------------------------

def update_staff(request, staff_id):
    # Get the logged-in user's Registration account
    bok = get_object_or_404(Registration, id=request.session.get('logg'))

    # Get the staff profile to update
    staff = get_object_or_404(StaffProfile, id=staff_id, registration=bok)

    if request.method == 'POST':
        name = request.POST.get('name')
        username = request.POST.get('user_name')
        password = request.POST.get('psw')
        # phone_number = request.POST.get('mobile_number')

        # Check if the username is being changed to an existing one
        if StaffProfile.objects.filter(username=username).exclude(id=staff.id).exists():
            messages.error(request, "Username already exists. Please choose another.")
            return render(request, 'update_staff.html', {'bok': bok, 'staff': staff})

        # Update staff fields
        staff.name = name
        staff.username = username
        # staff.phone_number = phone_number

        # Only update password if a new one is provided
        if password:
            staff.password = make_password(password)

        # Handle image upload
        photo = request.FILES.get('photo')
        if photo:
            staff.image = photo  # Assign UploadedFile directly

        staff.save()
        messages.success(request, "Staff profile updated successfully")
        return redirect('staff_list')

    return render(request, 'update_staff.html', {'bok': bok, 'staff': staff})
# -----------------------------

from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages

from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages

from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required

@login_required
def delete_staff(request, staff_id):
    # Get the logged-in user's Registration account
    bok = get_object_or_404(Registration, id=request.session.get('logg'))

    # Get the staff profile to delete
    staff = get_object_or_404(StaffProfile, id=staff_id, registration=bok)

    # Prevent deleting oneself
    if request.user.username == staff.username:
        messages.error(request, "You cannot delete your own account.")
        return redirect('staff_list')

    # Delete the staff
    staff.delete()
    messages.success(request, "Staff deleted successfully.")
    return redirect('staff_list')



def staff_logout(request):
    request.session.flush()
    messages.success(request, "You have been logged out.")
    return redirect("staff_login")


from decimal import Decimal
import json
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse


# -----------------------------
# POS View
# -----------------------------
from decimal import Decimal
import json
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps

from functools import wraps
from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required


def logged_in_staff(view_func):
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        try:
            # Get the Registration linked to the logged-in user
            registration = Registration.objects.get(user=request.user)
            # Get the first staff member for this registration
            staff = registration.staff_members.first()
            # Attach to request
            request.registration = registration
            request.staff = staff
            return view_func(request, *args, **kwargs)
        except Registration.DoesNotExist:
            # If no registration is found, redirect or return an error
            return redirect('login')
    return _wrapped_view
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from decimal import Decimal
import json
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse

def get_logged_in_staff(request):
    """
    Helper function to get the staff profile and registration for the logged-in user.
    Returns (staff, registration) or (None, None) if not found.
    """
    try:
        registration = Registration.objects.get(user=request.user)
        staff = registration.staff_members.first()  # you can implement selection logic here
        return staff, registration
    except Registration.DoesNotExist:
        return None, None

from decimal import Decimal
import json
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse

from decimal import Decimal
import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

def get_logged_in_staff(request):
    """
    Returns the StaffProfile and Registration based on the logged-in staff user.
    Assumes staff ID is stored in session at login.
    """
    staff_id = request.session.get('staff_id')  # store at staff login
    if not staff_id:
        return None, None

    try:
        staff = StaffProfile.objects.get(id=staff_id)
        registration = staff.registration
        return staff, registration
    except StaffProfile.DoesNotExist:
        return None, None

from decimal import Decimal
from django.shortcuts import render, get_object_or_404

from django.contrib.auth.decorators import login_required
import json
from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse


from decimal import Decimal
import json
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.utils import timezone

from decimal import Decimal
import json
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.utils import timezone

from decimal import Decimal
import json
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.utils import timezone

import json
from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse

from decimal import Decimal
import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse


def staff_pos(request):
    """
    Display POS interface for staff under a specific Registration account.
    """
    staff = None
    registration = None

    # Get staff or registration from session
    staff_id = request.session.get('staff_id')
    if staff_id:
        staff = get_object_or_404(StaffProfile, id=staff_id)
        registration = staff.registration
    else:
        reg_id = request.session.get('logg')
        if reg_id:
            registration = get_object_or_404(Registration, id=reg_id)

    if not registration or not registration.user:
        return render(request, "error.html", {"message": "Registration account not found or not authorized."})

    # Get categories and products
    selected_category = request.GET.get('category')
    categories = Category.objects.filter(created_by=registration.user)
    products = Product.objects.filter(created_by=registration.user)
    if selected_category:
        products = products.filter(category_id=selected_category)

    gst_setting = GSTSetting.objects.first()

    context = {
        'categories': categories,
        'products': products,
        'selected_category': int(selected_category) if selected_category else None,
        'gst_setting': gst_setting,
        'staff': staff,
        'registration': registration,
    }
    return render(request, 'staff_pos.html', context)

from decimal import Decimal
import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse


def submit_orderr(request):
    """
    Handles submitting an order from the POS interface.
    Supports full or partial payments and GST calculation.
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=400)

    staff = None
    registration = None

    # Get staff or registration
    staff_id = request.session.get('staff_id')
    if staff_id:
        staff = get_object_or_404(StaffProfile, id=staff_id)
        registration = staff.registration
    else:
        reg_id = request.session.get('logg')
        if reg_id:
            registration = get_object_or_404(Registration, id=reg_id)

    if not registration or not registration.user:
        return JsonResponse({'success': False, 'error': 'Staff not authorized.'}, status=403)

    try:
        data = json.loads(request.body)
        cart_items = data.get('cart', [])
        gst_enabled = data.get('gst_enabled', True)
        payment_method = data.get('payment_method')
        upi_app = data.get('upi_app')
        partial_amount = Decimal(str(data.get('partial_amount', 0)))

        # GST calculation
        gst_setting = GSTSetting.objects.first()
        gst_percentage = (
            Decimal(str(gst_setting.gst_percentage)) 
            if gst_setting and gst_setting.is_enabled and gst_enabled else Decimal('0.00')
        )

        # Token number
        last_order = Order.objects.filter(created_by=registration.user).order_by('-id').first()
        token_no = last_order.token_no + 1 if last_order and last_order.token_no else 1

        # Create order
        order = Order.objects.create(
            created_by=registration.user,
            staff=staff,
            gst_enabled=gst_enabled,
            token_no=token_no,
            is_new=True,
        )

        # Add order items
        subtotal = Decimal('0.00')
        for item in cart_items:
            product_id = item.get('id')
            quantity = int(item.get('qty', 1))
            price = Decimal(str(item.get('price', 0)))

            product = Product.objects.filter(id=product_id, created_by=registration.user).first()
            if not product:
                continue

            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price=price
            )
            subtotal += quantity * price

        # Compute GST and grand total
        gst_amount = (subtotal * gst_percentage / 100).quantize(Decimal('0.01'))
        sgst_amount = (gst_amount / 2).quantize(Decimal('0.01'))
        cgst_amount = (gst_amount / 2).quantize(Decimal('0.01'))
        grand_total = (subtotal + gst_amount).quantize(Decimal('0.01'))

        # Determine paid and balance amounts
        if payment_method.lower() == "partial_payment" and partial_amount > 0:
            paid_amount = partial_amount
            balance_amount = (grand_total - partial_amount).quantize(Decimal('0.01'))
            order.payment_method = "PARTIAL_PAYMENT"
        else:
            paid_amount = grand_total
            balance_amount = Decimal('0.00')
            order.payment_method = payment_method.upper()
            order.upi_app = upi_app.upper() if upi_app else None

        # Save totals in order
        order.total_amount = grand_total
        order.paid_amount = paid_amount
        order.balance_amount = balance_amount
        order.save()

        return JsonResponse({
            'success': True,
            'order_id': order.id,
            'token_no': order.token_no
        })

    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON format.'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)



from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from django.contrib.auth.decorators import login_required
from decimal import Decimal
from django.shortcuts import render

def get_logged_in_staff(request):
    """
    Returns the StaffProfile and Registration based on the logged-in staff user.
    Assumes staff ID is stored in session at login.
    """
    staff_id = request.session.get('staff_id')  # store at staff login
    if not staff_id:
        return None, None

    try:
        staff = StaffProfile.objects.get(id=staff_id)
        registration = staff.registration
        return staff, registration
    except StaffProfile.DoesNotExist:
        return None, None
from decimal import Decimal
from django.shortcuts import render

from decimal import Decimal
from django.shortcuts import render, get_object_or_404

from django.contrib.auth.decorators import login_required

def get_logged_in_staff(request):
    """Helper to get logged-in staff and registration account."""
    user = request.user
    # Try to get staff profile first
    staff = StaffProfile.objects.filter(username=user.username).first()
    # Get registration account (owner)
    registration = None
    if staff:
        registration = staff.registration
    else:
        registration = Registration.objects.filter(user=user).first()
    return staff, registration

from decimal import Decimal
from django.shortcuts import render, get_object_or_404

from decimal import Decimal


def staff_order(request):
    """
    Display orders for the currently logged-in staff or registration (owner).
    - If staff, show only orders assigned to them.
    - If registration, show only orders created by them.
    Includes GST, CGST, SGST, and grand total.
    """

    # --- Get logged-in staff or registration ---
    staff = None
    registration = None

    staff_id = request.session.get('staff_id')
    if staff_id:
        staff = get_object_or_404(StaffProfile, id=staff_id)
        registration = staff.registration
    else:
        reg_id = request.session.get('logg')
        if reg_id:
            registration = get_object_or_404(Registration, id=reg_id)

    if not registration or not registration.user:
        return render(request, "error.html", {"message": "Registration account not found or not authorized."})

    # --- Fetch GST settings ---
    gst_setting = GSTSetting.objects.first()
    gst_enabled = gst_setting.is_enabled if gst_setting else False
    gst_percentage = Decimal(gst_setting.gst_percentage) if gst_setting else Decimal('0.00')

    # --- Fetch orders for the logged-in user ---
    if staff:
        orders = Order.objects.filter(staff=staff)
    else:
        orders = Order.objects.filter(created_by=registration.user) if registration.user else Order.objects.none()

    orders = (
        orders.select_related( 'created_by', 'staff')
              .prefetch_related('items__product')
              .order_by('-created_at')
    )

    # --- Prepare data for template ---
    order_data = []
    for order in orders:
        subtotal = order.subtotal or Decimal('0.00')
        gst_amount = (subtotal * gst_percentage / 100).quantize(Decimal('0.01')) if gst_enabled else Decimal('0.00')
        cgst_amount = (gst_amount / 2).quantize(Decimal('0.01')) if gst_enabled else Decimal('0.00')
        sgst_amount = (gst_amount / 2).quantize(Decimal('0.01')) if gst_enabled else Decimal('0.00')
        grand_total = (subtotal + gst_amount).quantize(Decimal('0.01'))

        staff_info = None
        if order.staff:
            staff_info = {
                'name': order.staff.name,
                'role': order.staff.role,
                'phone_number': order.staff.phone_number,
                'image': order.staff.image.url if order.staff.image else None,
            }

        order_data.append({
            'id': order.id,
            'staff': staff_info,
            'created_at': order.created_at,
            'items': order.items.all(),
            'subtotal': subtotal,
            'gst_percentage': gst_percentage,
            'gst_amount': gst_amount,
            'cgst_amount': cgst_amount,
            'sgst_amount': sgst_amount,
            'grand_total': grand_total,
        })

    # --- Render template ---
    context = {
        'orders': order_data,
        'gst_enabled': gst_enabled,
        'gst_percentage': gst_percentage,
        'staff': staff,
        'registration': registration,
    }

    return render(request, 'staff_orders.html', context)




import os
import zipfile
from io import BytesIO
from django.conf import settings
from django.http import FileResponse

def download_database(request):
    db_path = os.path.join(settings.BASE_DIR, 'db.sqlite3')
    media_path = os.path.join(settings.MEDIA_ROOT)

    # Create an in-memory ZIP file
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
        # Add the SQLite3 database
        zip_file.write(db_path, 'db.sqlite3')

        # Add all media files
        for root, dirs, files in os.walk(media_path):
            for file in files:
                file_path = os.path.join(root, file)
                relative_path = os.path.relpath(file_path, media_path)
                zip_file.write(file_path, os.path.join('media', relative_path))

    zip_buffer.seek(0)

    # Return zip file as downloadable response
    return FileResponse(zip_buffer, as_attachment=True, filename='database_and_media.zip')


def download_now(request):
    return render(request,"download_now.html")

def download_device_app(request):
    return render(request,"download_device_app.html")

from decimal import Decimal, ROUND_HALF_UP
from django.shortcuts import render, get_object_or_404



def check(request):
    order = Order.objects.all()
    return render(request, "check.html", {"order": order})

from decimal import Decimal, ROUND_HALF_UP
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required


@login_required
def get_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, created_by=request.user)

    items = []
    for item in order.items.all():
        items.append({
            "item_id": item.id,
            "product": item.product.name,
            "product_id": item.product.id,
            "quantity": item.quantity,
            "price": float(item.price),
        })

    return JsonResponse({
        "order_id": order.id,
        "gst_enabled": order.gst_enabled,
        "items": items
    })


from django.shortcuts import render, get_object_or_404

from django.shortcuts import render, get_object_or_404

from decimal import Decimal
from django.shortcuts import render, get_object_or_404

from decimal import Decimal, ROUND_HALF_UP
from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required

from decimal import Decimal, ROUND_HALF_UP
from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required


def staff_print_bill(request, order_id):
    registration_id = request.session.get('staff_id')  # or 'logg'
    
    # Get StaffProfile
    staff = StaffProfile.objects.filter(registration_id=registration_id).first()
    registration = staff.registration if staff else None

    # Fetch order with related items and products
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        id=order_id
    )

    # Calculate subtotal from order items
    subtotal = Decimal('0.00')
    for item in order.items.all():
        subtotal += item.price * item.quantity
    subtotal = subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # GST Settings
    gst_setting = GSTSetting.objects.first()
    gst_enabled = bool(gst_setting and gst_setting.is_enabled)
    gst_percentage = Decimal(str(gst_setting.gst_percentage)) if gst_enabled else Decimal("0.00")

    # GST Calculations
    if gst_enabled:
        gst_amount = (subtotal * gst_percentage / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        cgst_amount = (gst_amount / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        sgst_amount = (gst_amount / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    else:
        gst_amount = cgst_amount = sgst_amount = Decimal("0.00")

    grand_total = (subtotal + gst_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # Pass to template
    context = {
        "order": order,
        "registration": registration,
        "gst_enabled": gst_enabled,
        "gst_percentage": float(gst_percentage),
        "cgst_percent": float(gst_percentage / 2),
        "sgst_percent": float(gst_percentage / 2),
        "cgst_amount": cgst_amount,
        "sgst_amount": sgst_amount,
        "gst_amount": gst_amount,
        "grand_total": grand_total,
        "subtotal": subtotal,
    }

    return render(request, "staff_print_bill.html", context)


from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
import json
from decimal import Decimal


@login_required
def daily_balance_page(request):
    user = request.user
    denominations = [10, 20, 50, 100, 200, 500]
    balances = DailyBalance.objects.filter(user=user)
    return render(request, 'balance.html', {'balances': balances, 'denominations': denominations})

@login_required
def get_daily_balance(request):
    balance = DailyBalance.get_or_create_for_date(request.user, timezone.localtime(timezone.now()).date())
    return JsonResponse({
        "success": True,
        "date": str(balance.date),
        "opening_balance": float(balance.opening_balance),
        "manual_cash": float(balance.manual_cash),
        "expenses_total": float(balance.expenses_total),
        "closing_balance": float(balance.closing_balance),
        "is_closed": balance.is_closed
    })

@login_required
def get_manual_cash_logs(request):
    balance = DailyBalance.get_or_create_for_date(request.user, timezone.localtime(timezone.now()).date())
    logs = balance.cash_logs.all().order_by('added_at')
    return JsonResponse({"logs": [{"id": log.id, "denomination": float(log.denomination),
                                   "count": log.count, "total": float(log.total),
                                   "added_at": log.added_at.strftime("%H:%M:%S")} for log in logs]})

@login_required
def get_expense_logs(request):
    balance = DailyBalance.get_or_create_for_date(request.user, timezone.localtime(timezone.now()).date())
    logs = balance.expense_logs.all().order_by('-added_at')
    return JsonResponse({"logs": [{"id": log.id, "description": log.description,
                                   "amount": float(log.amount),
                                   "added_at": log.added_at.strftime("%H:%M:%S")} for log in logs]})

@login_required
def add_manual_cash(request):
    if request.method != "POST": return JsonResponse({"success": False, "error": "POST required"})
    data = json.loads(request.body)
    balance = DailyBalance.get_or_create_for_date(request.user, timezone.localtime(timezone.now()).date())
    for entry in data.get("entries", []):
        denom = Decimal(entry.get("denomination", 0))
        count = int(entry.get("count", 0))
        if denom > 0 and count > 0:
            ManualCashLog.objects.create(balance=balance, denomination=denom, count=count)
    return JsonResponse({"success": True})

@login_required
def add_expense(request):
    if request.method != "POST": return JsonResponse({"success": False, "error": "POST required"})
    data = json.loads(request.body)
    description = data.get("description")
    amount = Decimal(data.get("amount", 0))
    if not description or amount <= 0: return JsonResponse({"success": False, "error": "Invalid data"})
    balance = DailyBalance.get_or_create_for_date(request.user, timezone.localtime(timezone.now()).date())
    ExpenseLog.objects.create(balance=balance, description=description, amount=amount)
    return JsonResponse({"success": True})

@csrf_exempt
def delete_manual_cash(request):
    if request.method != "POST": return JsonResponse({"success": False, "error": "POST required"})
    data = json.loads(request.body)
    log = get_object_or_404(ManualCashLog, id=data.get("id"))
    balance = log.balance
    log.delete()
    balance.manual_cash = sum(l.total for l in balance.cash_logs.all())
    balance.recalc_closing_balance()
    return JsonResponse({"success": True, "new_closing_balance": float(balance.closing_balance)})

@csrf_exempt
def delete_expense(request):
    if request.method != "POST": return JsonResponse({"success": False, "error": "POST required"})
    data = json.loads(request.body)
    log = get_object_or_404(ExpenseLog, id=data.get("id"))
    balance = log.balance
    log.delete()
    balance.expenses_total = sum(e.amount for e in balance.expense_logs.all())
    balance.recalc_closing_balance()
    return JsonResponse({"success": True, "new_closing_balance": float(balance.closing_balance)})


from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages

def pending_orders(request):
    bok = Registration.objects.get(id=request.session['logg'])
    # Get all orders with pending_amount > 0
    orders_with_pending = Order.objects.filter(pending_amount__gt=Decimal('0.00'))

    # Determine if there are new orders for alert
    has_new_orders = orders_with_pending.filter(is_new=True).exists()

    context = {
        'orders': orders_with_pending,
        'has_new_orders': has_new_orders,
        'bok':bok,
    }
    return render(request, 'pending.html', context)


def pending_orders(request):
    bok = Registration.objects.get(id=request.session['logg'])
    # Get all orders
    all_orders = Order.objects.all()

    # Filter orders with pending_amount > 0 (using property)
    pending_orders_list = [order for order in all_orders if order.pending_amount > Decimal('0.00')]

    # Check if there are new orders
    has_new_orders = any(order.is_new for order in pending_orders_list)

    context = {
        'orders': pending_orders_list,
        'has_new_orders': has_new_orders,
        'bok':bok,
    }
    return render(request, 'pending.html', context)


@login_required
def pending_orders(request):
    # Get Registration for logged-in user
    bok = Registration.objects.filter(user=request.user).first()

    # Only show orders created by this user with pending_amount > 0
    all_orders = Order.objects.filter(created_by=request.user)
    pending_orders_list = [order for order in all_orders if order.pending_amount > Decimal('0.00')]

    # Check if any new orders exist
    has_new_orders = any(order.is_new for order in pending_orders_list)

    context = {
        'orders': pending_orders_list,
        'has_new_orders': has_new_orders,
        'bok': bok,
    }
    return render(request, 'pending.html', context)


    

def deposit(request):
    
    return render(request, 'deposit.html')

from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone




@login_required
def list_balances_view(request):
    bok = Registration.objects.get(id=request.session['logg'])
    # Get the Registration instance for the logged-in user
    registration = Registration.objects.filter(user=request.user).first()

    # If no registration exists, return empty queryset
    if not registration:
        balances = DailyBalance.objects.none()
    else:
        # Fetch balances linked to this registration
        balances = DailyBalance.objects.filter(user=registration).select_related(
            "user"
        ).prefetch_related(
            Prefetch("denominations")
        ).order_by("-date", "shift_number")

    return render(request, "balances_list.html", {
        "balances": balances,
        "registration": registration,
        'bok': bok,
    })


from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone

# ---------------- Update Balance ----------------
def update_balance_view(request, pk):
    bok = Registration.objects.get(id=request.session['logg'])
    balance = get_object_or_404(DailyBalance, pk=pk)

    if request.method == 'POST':
        try:
            # Read editable fields
            opening = Decimal(request.POST.get('opening_balance', balance.opening_balance))
            cash_in = Decimal(request.POST.get('cash_in', balance.cash_in))
            cash_out = Decimal(request.POST.get('cash_out', balance.cash_out))
            closing = Decimal(request.POST.get('closing_balance', balance.closing_balance))

            # Assign to model
            balance.opening_balance = opening
            balance.cash_in = cash_in
            balance.cash_out = cash_out
            balance.closing_balance = closing

            # ---- CALCULATIONS ----
            expected_closing = opening + cash_in - cash_out
            variance = closing - expected_closing

            # Save variance in overall_balance
            balance.overall_balance = variance

            balance.save()
            messages.success(request, "Balance updated successfully.")

        except Exception as e:
            messages.error(request, "Invalid input. Please enter valid numeric values.")
            return redirect('update_balance', pk=pk)

        return redirect('list_balances')

    context = {
        'balance': balance,
        'bok': bok,
    }
    return render(request, 'balance_update.html', context)





@login_required
def all_users_page(request):
    users = Registration.objects.all()
    return render(request, 'all_users.html', {'users': users})


from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Registration, DailyBalance

@login_required
def user_daily_balances(request, user_id):
    """
    View to display daily balances for a specific employee (Registration).
    """
    # Get the Registration object
    reg_user = get_object_or_404(Registration, pk=user_id)

    # Make sure the linked User exists
    if not reg_user.user:
        messages.error(request, "This employee does not have a linked login account.")
        balances = DailyBalance.objects.none()
    else:
        # Fetch DailyBalance for the linked User instance
        balances = DailyBalance.objects.filter(user=reg_user.user).order_by('-date', '-shift_number')

    return render(request, 'user_balances.html', {
        'reg_user': reg_user,
        'balances': balances,
    })


@login_required
def edit_balance(request, balance_id):
    """
    Edit a balance dynamically via AJAX.
    """
    balance = get_object_or_404(DailyBalance, pk=balance_id)
    
    if request.method == "POST":
        # Update fields
        balance.date = request.POST.get('date')
        balance.opening_balance = request.POST.get('opening_balance')
        balance.closing_balance = request.POST.get('closing_balance')
        balance.is_closed = request.POST.get('is_closed') == 'true'
        balance.save()
        
        # Return JSON to update dynamically
        return JsonResponse({
            'id': balance.id,
            'date': str(balance.date),
            'opening_balance': str(balance.opening_balance),
            'closing_balance': str(balance.closing_balance),
            'is_closed': balance.is_closed
        })
    
    return JsonResponse({'error': 'Invalid request'}, status=400)





# ====================================================================
# --- Primary Imports ---
# ====================================================================
from django.shortcuts import render, redirect
from django.utils import timezone
from django.db import transaction
from django.db.models import Sum
from datetime import timedelta
from decimal import Decimal
from django.contrib import messages

# IMPORTANT: Ensure your models and utility functions are imported correctly
# from .models import DailyBalance, DenominationCount, Registration 
# from .utils import get_daily_summary # Or ensure this function is defined above/below

# ====================================================================
## ? Helper Function: Get Daily Summary Aggregation (Kept for reference)
# ====================================================================

## ? Helper Function: Get Daily Summary Aggregation (Kept for reference)
# ====================================================================



from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.utils import timezone


@login_required
def cashin_list(request):
    user = request.user
    items = CashIn.objects.filter(user=user).order_by('-created_at')

    # Filters
    filter_type = request.GET.get('filter', 'all')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    query = request.GET.get('q', '').strip()

    if filter_type != 'all':
        now = timezone.now()
        if filter_type == 'daily':
            items = items.filter(created_at__date=now.date())
        elif filter_type == 'weekly':
            start_week = now - timezone.timedelta(days=now.weekday())
            items = items.filter(created_at__date__gte=start_week.date())
        elif filter_type == 'monthly':
            items = items.filter(created_at__month=now.month, created_at__year=now.year)
        elif filter_type == 'yearly':
            items = items.filter(created_at__year=now.year)
        elif filter_type == 'custom' and start_date and end_date:
            items = items.filter(created_at__date__range=[start_date, end_date])

    if query:
        items = items.filter(description__icontains=query)

    # Pagination
    paginator = Paginator(items, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Total sum
    total_sum = items.aggregate(total=models.Sum('unit_amount'))['total'] or Decimal(0)

    context = {
        'items': page_obj,
        'page_obj': page_obj,
        'filter_type': filter_type,
        'start_date': start_date or '',
        'end_date': end_date or '',
        'query': query,
        'total_sum': total_sum,
    }
    return render(request, 'cashin_list.html', context)


@login_required
def cashin_create(request):
    if request.method == "POST":
        description = request.POST.get("description", "").strip()
        amount = request.POST.get("unit_amount", "0").strip()
        payment_type = request.POST.get("payment_type", "cash").strip()

        # NEW: manual date
        manual_date = request.POST.get("manual_date") or None

        # Get UPI or Card if applicable
        upi_app = request.POST.get("upi_app") if payment_type == "upi" else None
        card_type = request.POST.get("card_type") if payment_type == "card" else None

        # Convert amount safely
        try:
            unit_amount = Decimal(amount or 0)
        except:
            unit_amount = Decimal(0)

        # Create CashIn record
        CashIn.objects.create(
            user=request.user,
            description=description or None,
            unit_amount=unit_amount,
            payment_type=payment_type,   # FIX: missing earlier
            upi_app=upi_app,
            card_type=card_type,
            manual_date=manual_date       # NEW FIELD SAVED
        )

        return redirect("cashin_list")

    # GET request: render form
    return render(request, "cashin_create.html")
@login_required
def cashin_update(request, pk):
    cashin = get_object_or_404(CashIn, pk=pk)

    if request.method == "POST":
        description = request.POST.get("description", "").strip()
        amount = request.POST.get("unit_amount", "0").strip()
        payment_type = request.POST.get("payment_type", "cash").strip()

        # NEW: manual date
        manual_date = request.POST.get("manual_date") or None

        # Get UPI or Card if applicable
        upi_app = request.POST.get("upi_app") if payment_type == "upi" else None
        card_type = request.POST.get("card_type") if payment_type == "card" else None

        # Convert amount safely
        try:
            unit_amount = Decimal(amount or 0)
        except:
            unit_amount = Decimal(0)

        # Update record
        cashin.description = description or None
        cashin.unit_amount = unit_amount
        cashin.payment_type = payment_type
        cashin.upi_app = upi_app
        cashin.card_type = card_type
        cashin.manual_date = manual_date  # NEW FIELD UPDATED

        cashin.save()

        return redirect("cashin_list")

    # GET: show form with existing data
    return render(request, "cashin_update.html", {"cashin": cashin})


def cashin_delete(request, pk):
    item = get_object_or_404(CashIn, pk=pk)
    item.delete()
    return redirect("cashin_list")

    



@login_required
def cashout_list(request):
    bok = Registration.objects.get(id=request.session['logg'])
    items = CashOut.objects.filter(user=request.user).order_by('-created_at')

    # --- Filtering ---
    filter_type = request.GET.get('filter', 'all')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    now = timezone.now()

    if filter_type == 'weekly':
        items = items.filter(created_at__gte=now - timedelta(days=7))
    elif filter_type == 'monthly':
        items = items.filter(created_at__month=now.month, created_at__year=now.year)
    elif filter_type == 'yearly':
        items = items.filter(created_at__year=now.year)
    elif filter_type == 'custom' and start_date and end_date:
        items = items.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)

    # --- Search ---
    search_query = request.GET.get('search', '')
    if search_query:
        items = items.filter(description__icontains=search_query)

    # --- Pagination ---
    per_page_options = [10, 25, 50, 100]
    try:
        per_page = int(request.GET.get('per_page', 10))
        if per_page not in per_page_options:
            per_page = 10
    except (ValueError, TypeError):
        per_page = 10

    paginator = Paginator(items, per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    total_sum = items.aggregate(total=Sum('unit_amount'))['total'] or Decimal(0)

    context = {
        "items": page_obj,
        "page_obj": page_obj,
        "filter_type": filter_type,
        "start_date": start_date,
        "end_date": end_date,
        "search_query": search_query,
        "total_sum": total_sum,
        "per_page": per_page,
        "per_page_options": per_page_options,
        "paginator": paginator,
        'bok':bok,
    }

    return render(request, "cashout_list.html", context)

@login_required
def cashout_create(request):
    if request.method == "POST":
        description = request.POST.get("description", "").strip()
        amount = request.POST.get("unit_amount", "0").strip()
        payment_type = request.POST.get("payment_type", "cash").strip()

        # NEW: manual date
        manual_date = request.POST.get("manual_date") or None

        # UPI or Card if applicable
        upi_app = request.POST.get("upi_app") if payment_type == "upi" else None
        card_type = request.POST.get("card_type") if payment_type == "card" else None

        # Convert amount
        try:
            unit_amount = Decimal(amount or 0)
        except:
            unit_amount = Decimal(0)

        # Create CashOut record
        CashOut.objects.create(
            user=request.user,
            description=description or None,
            unit_amount=unit_amount,
            payment_type=payment_type,
            upi_app=upi_app,
            card_type=card_type,
            manual_date=manual_date,   # NEW FIELD SAVED
        )

        return redirect("cashout_list")

    # GET: render form
    return render(request, "cashout_create.html")


@login_required
def cashout_update(request, pk):
    cashout = get_object_or_404(CashOut, pk=pk)

    if request.method == "POST":
        description = request.POST.get("description", "").strip()
        amount = request.POST.get("unit_amount", "0").strip()
        payment_type = request.POST.get("payment_type", "cash").strip()

        # NEW: manual date
        manual_date = request.POST.get("manual_date") or None

        # UPI or Card
        upi_app = request.POST.get("upi_app") if payment_type == "upi" else None
        card_type = request.POST.get("card_type") if payment_type == "card" else None

        # Convert amount safely
        try:
            unit_amount = Decimal(amount or 0)
        except:
            unit_amount = Decimal(0)

        # Update record
        cashout.description = description or None
        cashout.unit_amount = unit_amount
        cashout.payment_type = payment_type
        cashout.upi_app = upi_app
        cashout.card_type = card_type
        cashout.manual_date = manual_date  # NEW FIELD UPDATED

        cashout.save()
        return redirect("cashout_list")

    # GET: return filled form
    return render(request, "cashout_update.html", {"cashout": cashout})



def cashout_delete(request, pk):
    item = get_object_or_404(CashOut, pk=pk)
    item.delete()
    return redirect("cashout_list")


from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .models import CashIn




from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404


@login_required
def cashin_create_balances(request):
    if request.method == "POST":
        description = request.POST.get("description", "").strip()
        amount = request.POST.get("unit_amount", "0").strip()
        payment_type = request.POST.get("payment_type", "cash").strip()  # 'cash', 'upi', 'card'

        # Get UPI or Card if applicable
        upi_app = request.POST.get("upi_app") if payment_type == "upi" else None
        card_type = request.POST.get("card_type") if payment_type == "card" else None

        # Convert amount safely
        try:
            unit_amount = Decimal(amount)
        except:
            unit_amount = Decimal(0)

        # Create CashIn record
        CashIn.objects.create(
            user=request.user,
            description=description or None,
            unit_amount=unit_amount,
            payment_type=payment_type,
            upi_app=upi_app,
            card_type=card_type
        )

        return redirect("close_shift")

    # GET request: render form
    return render(request, "balance.html")


@login_required
def cashout_create_balances(request):
    if request.method == "POST":
        description = request.POST.get("description", "").strip()
        amount = request.POST.get("unit_amount", "0").strip()
        payment_type = request.POST.get("payment_type", "cash").strip()  # 'cash', 'upi', 'card'

        # Get UPI or Card if applicable
        upi_app = request.POST.get("upi_app") if payment_type == "upi" else None
        card_type = request.POST.get("card_type") if payment_type == "card" else None

        # Convert amount safely
        try:
            unit_amount = Decimal(amount)
        except:
            unit_amount = Decimal(0)

        # Create CashOut record
        CashOut.objects.create(
            user=request.user,
            description=description or None,
            unit_amount=unit_amount,
            payment_type=payment_type,
            upi_app=upi_app,
            card_type=card_type,
        )

        return redirect("close_shift")

    # GET request: render form
    return render(request, "balance.html")











# -----------------------
# Helper: Calculate Opening Balance
# -----------------------
def calculate_opening_balance(user: Registration, date, shift_number):
    if shift_number == 1:
        yesterday = date - timedelta(days=1)
        if DailyBalance.objects.filter(user=user, date=yesterday, is_closed=True, final_close=True).exists():
            return Decimal('0.00')
        agg = DailyBalance.objects.filter(user=user, date=yesterday, is_closed=True).aggregate(total=Sum('closing_balance'))
        return agg.get('total') or Decimal('0.00')
    else:
        prev = DailyBalance.objects.filter(user=user, date=date, shift_number=shift_number-1, is_closed=True).first()
        return prev.closing_balance if prev else Decimal('0.00')

# -----------------------
# Helper: Daily Summary
# -----------------------
def get_daily_summary(target_date, user=None):
    qs = DailyBalance.objects.filter(date=target_date, is_closed=True)
    if user:
        qs = qs.filter(user=user)
    agg = qs.aggregate(
        total_opening=Sum('opening_balance'),
        total_actual_closing=Sum('closing_balance'),
        total_overall=Sum('overall_balance')
    )
    return {
        'total_opening': agg.get('total_opening') or Decimal('0.00'),
        'total_actual_closing': agg.get('total_actual_closing') or Decimal('0.00'),
        'total_overall': agg.get('total_overall') or Decimal('0.00'),
        'daily_discrepancy': (agg.get('total_actual_closing') or Decimal('0.00')) -
                             (agg.get('total_overall') or Decimal('0.00'))
    }




def reports(request):
    # ---------------------- GET LOGGED-IN USER'S REGISTRATION ----------------------
    registration = Registration.objects.filter(user=request.user).first()

    # ---------------------- DATE FILTER ----------------------
    selected_filter = request.GET.get('filter', 'today')
    start_date_str = request.GET.get('start')
    end_date_str = request.GET.get('end')
    today = timezone.localdate()

    if selected_filter == 'today':
        start = end = today
    elif selected_filter == 'week':
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
    elif selected_filter == 'month':
        start = today.replace(day=1)
        end = today
    elif selected_filter == 'year':
        start = today.replace(month=1, day=1)
        end = today
    elif selected_filter == 'custom' and start_date_str and end_date_str:
        start = timezone.datetime.strptime(start_date_str, "%Y-%m-%d").date()
        end = timezone.datetime.strptime(end_date_str, "%Y-%m-%d").date()
    else:
        start = end = today

    # ---------------------- BASIC COUNTS ----------------------
    total_products = Product.objects.filter(
        created_by=request.user,
        created_at__date__gte=start,
        created_at__date__lte=end
    ).count()

    total_categories = Category.objects.filter(
        created_by=request.user,
        created_at__date__gte=start,
        created_at__date__lte=end
    ).count() if hasattr(Category, 'created_by') else Category.objects.count()

    total_employees = StaffProfile.objects.filter(registration=registration).count() if registration else 0

    # ---------------------- FILTER ORDERS ----------------------
    filtered_orders = Order.objects.filter(
        created_by=request.user,
        created_at__date__gte=start,
        created_at__date__lte=end
    ).prefetch_related('items', 'cash_payments', 'upi_payments', 'card_payments', 'credit_payments')

    filtered_orders_count = filtered_orders.count()
    total_sales = sum(order.grand_total for order in filtered_orders)

    # ---------------------- DAILY BALANCES ----------------------
    balances = DailyBalance.objects.filter(
        user=request.user,  # use actual User field
        date__gte=start,
        date__lte=end
    ).prefetch_related('denominations')

    overall_balance = sum(b.overall_balance or 0 for b in balances)
    cash_in = sum(b.cash_in or 0 for b in balances)
    cash_out = sum(b.cash_out or 0 for b in balances)
    closing_balance = sum(b.closing_balance or 0 for b in balances)

    # ---------------------- DENOMINATIONS ----------------------
    denominations_data = []
    for b in balances:
        denominations_data.append({
            'date': str(b.date),
            'shift_number': b.shift_number,
            'denominations': list(b.denominations.all())
        })

    # ---------------------- PAYMENT SPLITS ----------------------
    cash_total = sum(p.amount or 0 for p in CashPayment.objects.filter(order__in=filtered_orders))
    pending_total = sum(p.amount or 0 for p in PendingPayment.objects.filter(order__in=filtered_orders))

    upi_payments = UPIPayment.objects.filter(order__in=filtered_orders)
    gpay_total = sum(p.amount or 0 for p in upi_payments if (p.upi_app or '').upper() == 'GPAY')
    phonepe_total = sum(p.amount or 0 for p in upi_payments if (p.upi_app or '').upper() == 'PHONEPE')
    paytm_total = sum(p.amount or 0 for p in upi_payments if (p.upi_app or '').upper() == 'PAYTM')
    upi_total = gpay_total + phonepe_total + paytm_total

    card_payments = CardPayment.objects.filter(order__in=filtered_orders)
    debit_total = sum(p.amount or 0 for p in card_payments if (p.card_type or '').upper() == 'DEBIT')
    credit_card_total = sum(p.amount or 0 for p in card_payments if (p.card_type or '').upper() == 'CREDIT')
    card_total = debit_total + credit_card_total

    credit_total = sum(p.amount or 0 for p in CreditPayment.objects.filter(order__in=filtered_orders))

    # ---------------------- ORDERS TREND ----------------------
    grouped_orders = defaultdict(Decimal)
    for order in filtered_orders.order_by("created_at"):
        grouped_orders[order.created_at.date()] += order.grand_total

    orders_trend = [
        {"date": str(k), "amount": float(v)}
        for k, v in grouped_orders.items()
    ]

    # ---------------------- CASH FLOW TREND ----------------------
    grouped_cash_flow = defaultdict(lambda: {"cash_in": Decimal(0), "cash_out": Decimal(0)})
    for b in balances.order_by("date"):
        grouped_cash_flow[b.date]["cash_in"] += b.cash_in or 0
        grouped_cash_flow[b.date]["cash_out"] += b.cash_out or 0

    cash_flow_trend = [
        {"date": str(k), "cash_in": float(v["cash_in"]), "cash_out": float(v["cash_out"])}
        for k, v in grouped_cash_flow.items()
    ]

    # ---------------------- CONTEXT ----------------------
    context = {
        'registration': registration,
        'selected_filter': selected_filter,
        'start_date': start,
        'end_date': end,
        'total_products': total_products,
        'total_categories': total_categories,
        'total_employees': total_employees,
        'filtered_orders': filtered_orders,
        'filtered_orders_count': filtered_orders_count,
        'total_sales': float(total_sales),
        'overall_balance': float(overall_balance),
        'cash_in': float(cash_in),
        'cash_out': float(cash_out),
        'closing_balance': float(closing_balance),
        'denominations_data': denominations_data,
        'orders_trend_json': json.dumps(orders_trend),
        'cash_flow_trend_json': json.dumps(cash_flow_trend),
        'cash_total': float(cash_total),
        'upi_total': float(upi_total),
        'gpay_total': float(gpay_total),
        'phonepe_total': float(phonepe_total),
        'paytm_total': float(paytm_total),
        'card_total': float(card_total),
        'debit_total': float(debit_total),
        'credit_card_total': float(credit_card_total),
        'credit_total': float(credit_total),
        'pending_total': float(pending_total),
    }

    return render(request, 'reports.html', context)

from django.shortcuts import render, redirect
from django.http import JsonResponse

from django.views.decorators.http import require_GET, require_POST

# --- Search Customer API ---
@require_GET
def search_customer(request):
    query = request.GET.get('q', '').strip()
    if not query:
        return JsonResponse({'results': []})

    customers = Customer.objects.filter(
        name__icontains=query
    ) | Customer.objects.filter(contact__icontains=query)

    results = [
        {'id': c.id, 'name': c.name, 'contact': c.contact, 'address': c.address or ''}
        for c in customers
    ]
    return JsonResponse({'results': results})



# List all customers
def customer_list(request):
    bok = Registration.objects.get(id=request.session['logg'])
    customers = Customer.objects.all().order_by('-id')
    return render(request, 'customer_list.html', {'customers': customers,'bok':bok})

# Add new customer
def add_customer(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        contact = request.POST.get('contact', '').strip()
        address = request.POST.get('address', '').strip()
        if name or contact:
            Customer.objects.create(name=name, contact=contact, address=address)
    return redirect('customer_list')



def add_customer_ajax(request):
    if request.method == "POST":
        name = request.POST.get("name")
        contact = request.POST.get("contact")
        address = request.POST.get("address")

        c = Customer.objects.create(name=name, contact=contact, address=address)

        return JsonResponse({
            "success": True,
            "customer": {
                "id": c.id,
                "name": c.name,
                "contact": c.contact,
                "address": c.address
            }
        })

    return JsonResponse({"success": False})

# Edit existing customer
def edit_customer(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        customer.name = request.POST.get('name', '').strip()
        customer.contact = request.POST.get('contact', '').strip()
        customer.address = request.POST.get('address', '').strip()
        if customer.name or customer.contact:
            customer.save()
    return redirect('customer_list')

# Delete customer
def delete_customer(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        customer.delete()
    return redirect('customer_list')



# views.py
import json
from decimal import Decimal, InvalidOperation

from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt  # usually not needed if using X-CSRFToken
from django.shortcuts import get_object_or_404


# views.py

from decimal import Decimal

from decimal import Decimal
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json


from decimal import Decimal
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.db import transaction
import json


@login_required
@csrf_exempt
def update_split_payment(request):
    """
    Edit existing split payments or repay balance for an order.
    """
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request method"})

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"success": False, "error": "Invalid JSON"})

    order_id = data.get("order_id")
    payments_list = data.get("payments", [])

    if not order_id:
        return JsonResponse({"success": False, "error": "Order ID required"})

    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return JsonResponse({"success": False, "error": "Order not found"})

    try:
        with transaction.atomic():
            # -------------------------------
            # Get existing split payment or create new
            # -------------------------------
            sp, _ = SplitPayment.objects.get_or_create(order=order)

            # Initialize amounts from existing split payment
            payment_kwargs = {
                "cash_amount": sp.cash_amount,
                "credit_amount": sp.credit_amount,
                "gpay_amount": sp.gpay_amount,
                "phonepe_amount": sp.phonepe_amount,
                "paytm_amount": sp.paytm_amount,
                "axis_amount": sp.axis_amount,
                "hdfc_amount": sp.hdfc_amount,
                "icici_amount": sp.icici_amount,
                "sbi_amount": sp.sbi_amount,
            }

            total_paid = sum(payment_kwargs.values())

            # -------------------------------
            # Update/Add payments
            # -------------------------------
            for p in payments_list:
                method = p.get("method", "").upper()
                amount = Decimal(p.get("amount", 0))
                if amount <= 0:
                    continue
                total_paid += amount

                if method == "CASH":
                    payment_kwargs["cash_amount"] += amount
                elif method == "CREDIT":
                    payment_kwargs["credit_amount"] += amount
                elif method == "CARD":
                    payment_kwargs["axis_amount"] += amount
                elif method == "UPI":
                    upi_app = p.get("upi_app", "").upper()
                    if upi_app == "GPAY":
                        payment_kwargs["gpay_amount"] += amount
                    elif upi_app == "PHONEPE":
                        payment_kwargs["phonepe_amount"] += amount
                    elif upi_app == "PAYTM":
                        payment_kwargs["paytm_amount"] += amount
                    else:
                        payment_kwargs["gpay_amount"] += amount
                elif method == "GPAY":
                    payment_kwargs["gpay_amount"] += amount
                elif method == "PHONEPE":
                    payment_kwargs["phonepe_amount"] += amount
                elif method == "PAYTM":
                    payment_kwargs["paytm_amount"] += amount
                elif method == "AXIS":
                    payment_kwargs["axis_amount"] += amount
                elif method == "HDFC":
                    payment_kwargs["hdfc_amount"] += amount
                elif method == "ICICI":
                    payment_kwargs["icici_amount"] += amount
                elif method == "SBI":
                    payment_kwargs["sbi_amount"] += amount

            # -------------------------------
            # Update remaining amount & order
            # -------------------------------
            payment_kwargs["remaining_amount"] = max(order.grand_total - total_paid, Decimal("0.00"))

            # Update the SplitPayment record
            for field, value in payment_kwargs.items():
                setattr(sp, field, value)
            sp.save()

            # Update order fields
            order.payment_method = "SPLIT" if total_paid != order.grand_total else "FULL"
            order.pending_amount = max(order.grand_total - total_paid, Decimal("0.00"))
            order.save()

            return JsonResponse({
                "success": True,
                "split_payment_id": sp.id,
                "pending_amount": str(order.pending_amount)
            })

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})
from decimal import Decimal
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.db import transaction
import json


@login_required
@csrf_exempt
def repay_split_payment(request):
    """
    Repay pending balance for an order with selected payment method (Cash, Card, UPI apps, etc.)
    """
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request method"})

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"success": False, "error": "Invalid JSON"})

    order_id = data.get("order_id")
    payments_list = data.get("payments", [])

    if not order_id:
        return JsonResponse({"success": False, "error": "Order ID required"})

    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return JsonResponse({"success": False, "error": "Order not found"})

    try:
        with transaction.atomic():
            # Get existing split payment or create new
            sp, _ = SplitPayment.objects.get_or_create(order=order)

            # Initialize existing payment amounts
            payment_kwargs = {
                "cash_amount": sp.cash_amount,
                "credit_amount": sp.credit_amount,
                "gpay_amount": sp.gpay_amount,
                "phonepe_amount": sp.phonepe_amount,
                "paytm_amount": sp.paytm_amount,
                "axis_amount": sp.axis_amount,
                "hdfc_amount": sp.hdfc_amount,
                "icici_amount": sp.icici_amount,
                "sbi_amount": sp.sbi_amount,
            }

            total_paid = sum(payment_kwargs.values())

            # Process new repayment entries
            for p in payments_list:
                method = p.get("method", "").upper()
                amount = Decimal(p.get("amount", 0))
                if amount <= 0:
                    continue

                total_paid += amount

                # Map payment methods to fields
                if method == "CASH":
                    payment_kwargs["cash_amount"] += amount
                elif method == "CREDIT":
                    payment_kwargs["credit_amount"] += amount
                elif method == "CARD":
                    # Default card to Axis (or you can allow bank selection)
                    bank = p.get("bank", "AXIS").upper()
                    if bank == "AXIS":
                        payment_kwargs["axis_amount"] += amount
                    elif bank == "HDFC":
                        payment_kwargs["hdfc_amount"] += amount
                    elif bank == "ICICI":
                        payment_kwargs["icici_amount"] += amount
                    elif bank == "SBI":
                        payment_kwargs["sbi_amount"] += amount
                    else:
                        payment_kwargs["axis_amount"] += amount
                elif method == "UPI":
                    upi_app = p.get("upi_app", "").upper()
                    if upi_app == "GPAY":
                        payment_kwargs["gpay_amount"] += amount
                    elif upi_app == "PHONEPE":
                        payment_kwargs["phonepe_amount"] += amount
                    elif upi_app == "PAYTM":
                        payment_kwargs["paytm_amount"] += amount
                    else:
                        payment_kwargs["gpay_amount"] += amount
                elif method == "GPAY":
                    payment_kwargs["gpay_amount"] += amount
                elif method == "PHONEPE":
                    payment_kwargs["phonepe_amount"] += amount
                elif method == "PAYTM":
                    payment_kwargs["paytm_amount"] += amount
                elif method == "AXIS":
                    payment_kwargs["axis_amount"] += amount
                elif method == "HDFC":
                    payment_kwargs["hdfc_amount"] += amount
                elif method == "ICICI":
                    payment_kwargs["icici_amount"] += amount
                elif method == "SBI":
                    payment_kwargs["sbi_amount"] += amount

            # Update remaining amount
            payment_kwargs["remaining_amount"] = max(order.grand_total - total_paid, Decimal("0.00"))

            # Save updated split payment
            for field, value in payment_kwargs.items():
                setattr(sp, field, value)
            sp.save()

            # Update order info
            order.payment_method = "SPLIT" if total_paid != order.grand_total else "FULL"
            order.pending_amount = max(order.grand_total - total_paid, Decimal("0.00"))
            order.save()

            return JsonResponse({
                "success": True,
                "split_payment_id": sp.id,
                "pending_amount": str(order.pending_amount)
            })

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})

from decimal import Decimal
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.db import transaction
import json


@login_required
@csrf_exempt
def repay_split_payment(request):
    """
    Repay pending balance for an order with selected payment method (Cash, Card, UPI apps, etc.)
    """
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request method"})

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"success": False, "error": "Invalid JSON"})

    order_id = data.get("order_id")
    payments_list = data.get("payments", [])

    if not order_id:
        return JsonResponse({"success": False, "error": "Order ID required"})

    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        return JsonResponse({"success": False, "error": "Order not found"})

    try:
        with transaction.atomic():
            # Get existing split payment or create new
            sp, _ = SplitPayment.objects.get_or_create(order=order)

            # Initialize existing payment amounts
            payment_kwargs = {
                "cash_amount": sp.cash_amount,
                "credit_amount": sp.credit_amount,
                "gpay_amount": sp.gpay_amount,
                "phonepe_amount": sp.phonepe_amount,
                "paytm_amount": sp.paytm_amount,
                "axis_amount": sp.axis_amount,
                "hdfc_amount": sp.hdfc_amount,
                "icici_amount": sp.icici_amount,
                "sbi_amount": sp.sbi_amount,
            }

            total_paid = sum(payment_kwargs.values())

            # Process new repayment entries
            for p in payments_list:
                method = p.get("method", "").upper()
                amount = Decimal(p.get("amount", 0))
                if amount <= 0:
                    continue

                total_paid += amount

                # Map payment methods to fields
                if method == "CASH":
                    payment_kwargs["cash_amount"] += amount
                elif method == "CREDIT":
                    payment_kwargs["credit_amount"] += amount
                elif method == "CARD":
                    # Default card to Axis (or you can allow bank selection)
                    bank = p.get("bank", "AXIS").upper()
                    if bank == "AXIS":
                        payment_kwargs["axis_amount"] += amount
                    elif bank == "HDFC":
                        payment_kwargs["hdfc_amount"] += amount
                    elif bank == "ICICI":
                        payment_kwargs["icici_amount"] += amount
                    elif bank == "SBI":
                        payment_kwargs["sbi_amount"] += amount
                    else:
                        payment_kwargs["axis_amount"] += amount
                elif method == "UPI":
                    upi_app = p.get("upi_app", "").upper()
                    if upi_app == "GPAY":
                        payment_kwargs["gpay_amount"] += amount
                    elif upi_app == "PHONEPE":
                        payment_kwargs["phonepe_amount"] += amount
                    elif upi_app == "PAYTM":
                        payment_kwargs["paytm_amount"] += amount
                    else:
                        payment_kwargs["gpay_amount"] += amount
                elif method == "GPAY":
                    payment_kwargs["gpay_amount"] += amount
                elif method == "PHONEPE":
                    payment_kwargs["phonepe_amount"] += amount
                elif method == "PAYTM":
                    payment_kwargs["paytm_amount"] += amount
                elif method == "AXIS":
                    payment_kwargs["axis_amount"] += amount
                elif method == "HDFC":
                    payment_kwargs["hdfc_amount"] += amount
                elif method == "ICICI":
                    payment_kwargs["icici_amount"] += amount
                elif method == "SBI":
                    payment_kwargs["sbi_amount"] += amount

            # Update remaining amount
            payment_kwargs["remaining_amount"] = max(order.grand_total - total_paid, Decimal("0.00"))

            # Save updated split payment
            for field, value in payment_kwargs.items():
                setattr(sp, field, value)
            sp.save()

            # Update order info
            order.payment_method = "SPLIT" if total_paid != order.grand_total else "FULL"
            order.pending_amount = max(order.grand_total - total_paid, Decimal("0.00"))
            order.save()

            return JsonResponse({
                "success": True,
                "split_payment_id": sp.id,
                "pending_amount": str(order.pending_amount)
            })

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})


from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse




from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta, datetime

@login_required
def credit_list(request):
    bok = Registration.objects.get(id=request.session['logg'])
    user = request.user

    # ---------------- DATE FILTER ----------------
    selected_filter = request.GET.get('filter', 'today')
    start_date_str = request.GET.get('start')
    end_date_str = request.GET.get('end')

    today = timezone.localdate()
    start = end = today

    if selected_filter == 'today':
        start = end = today

    elif selected_filter == 'yesterday':
        start = end = today - timedelta(days=1)

    elif selected_filter == 'week':
        start = today - timedelta(days=today.weekday())  # Monday
        end = start + timedelta(days=6)

    elif selected_filter == 'month':
        start = today.replace(day=1)
        end = today

    elif selected_filter == 'year':
        start = today.replace(month=1, day=1)
        end = today

    elif selected_filter == 'custom' and start_date_str and end_date_str:
        try:
            start = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            start = end = today

    # ---------------- BASE QUERY ----------------
    payments = CreditPayment.objects.select_related(
        'order',
        'order__customer',
        'credit_account',
        'credit_account__customer'
    ).prefetch_related('repayments').filter(
        order__created_by=user,
        created_at__date__range=(start, end)
    ).order_by('-created_at')

    # ---------------- SEARCH FILTER ----------------
    search = request.GET.get('search', '').strip()
    if search:
        payments = payments.filter(
            Q(order__customer__name__icontains=search) |
            Q(order__customer__contact__icontains=search) |
            Q(order__id__icontains=search)
        )

    return render(request, 'credit_list.html', {
        'payments': payments,
        'search': search,
        'bok': bok,
        'selected_filter': selected_filter,
        'start': start,
        'end': end,
    })

@login_required
@transaction.atomic
def repay_credit(request):
    if request.method != 'POST':
        messages.error(request, "Invalid request")
        return redirect(reverse('credit-list'))

    # required POST fields
    cp_id = request.POST.get('credit_payment_id')  # hidden field in form
    amount_raw = request.POST.get('amount')
    method = request.POST.get('repayment_method')
    upi_app = request.POST.get('upi_app') or None
    card_type = request.POST.get('card_type') or None

    if not cp_id:
        messages.error(request, "Missing credit payment reference.")
        return redirect(reverse('credit-list'))

    credit_payment = get_object_or_404(CreditPayment, pk=cp_id)
    order = credit_payment.order

    # parse amount
    try:
        amount = Decimal(amount_raw)
    except (InvalidOperation, TypeError):
        messages.error(request, "Enter a valid amount.")
        return redirect(reverse('credit-list'))

    if amount <= Decimal('0.00'):
        messages.error(request, "Amount must be greater than zero.")
        return redirect(reverse('credit-list'))

    remaining = credit_payment.remaining_amount
    if amount > remaining:
        messages.error(request, f"Amount exceeds remaining credit (?{remaining}).")
        return redirect(reverse('credit_list'))

    # create repayment and update related models
    with transaction.atomic():
        repayment = CreditRepayment.objects.create(
            order=order,
            credit_payment=credit_payment,
            repayment_method=method,
            upi_app=upi_app if method == 'UPI' else None,
            card_type=card_type if method == 'CARD' else None,
            amount=amount
        )

        # Update CreditAccount.used_credit (reduce by repayment)
        acct = credit_payment.credit_account
        if acct:
            try:
                acct.used_credit = Decimal(acct.used_credit) - Decimal(amount)
            except Exception:
                acct.used_credit = Decimal('0.00')
            if acct.used_credit < Decimal('0.00'):
                acct.used_credit = Decimal('0.00')
            acct.save()

        # Update Order.pending_amount (reduce by repayment)
        try:
            order.pending_amount = Decimal(order.pending_amount) - Decimal(amount)
        except Exception:
            # fallback: set to calculated_pending minus amount if field not reliable
            try:
                order.pending_amount = max(order.calculated_pending - Decimal(amount), Decimal('0.00'))
            except Exception:
                order.pending_amount = Decimal('0.00')

        if order.pending_amount < Decimal('0.00'):
            order.pending_amount = Decimal('0.00')
        order.save()

        # Update CreditPayment.is_partial if fully repaid
        if credit_payment.remaining_amount <= Decimal('0.00'):
            credit_payment.is_partial = False
            credit_payment.save(update_fields=['is_partial'])

    messages.success(request, f"Saved repayment ?{amount} for CreditPayment #{credit_payment.id}")
    return redirect(reverse('credit_list'))





@login_required
@transaction.atomic
def credit_repayment_edit(request, pk):
    repayment = get_object_or_404(CreditRepayment, pk=pk)
    credit_payment = repayment.credit_payment
    order = repayment.order

    if request.method == "POST":
        amount_raw = request.POST.get("amount")
        method = request.POST.get("repayment_method")
        upi_app = request.POST.get("upi_app") or None
        card_type = request.POST.get("card_type") or None

        # Convert amount
        try:
            amount = Decimal(amount_raw)
        except:
            messages.error(request, "Enter valid amount")
            return redirect(request.path)

        if amount <= 0:
            messages.error(request, "Amount must be greater than 0")
            return redirect(request.path)

        # Restore old values before updating
        with transaction.atomic():

            # 1??? Restore original repayment amount to account & order
            original_amount = repayment.amount

            # Restore used_credit
            acct = credit_payment.credit_account
            if acct:
                acct.used_credit += original_amount
                acct.save()

            # Restore pending
            order.pending_amount += original_amount
            order.save()

            # 2??? Apply NEW values
            repayment.amount = amount
            repayment.repayment_method = method
            repayment.upi_app = upi_app if method == "UPI" else None
            repayment.card_type = card_type if method == "CARD" else None
            repayment.save()

            # 3??? Apply updated reductions
            if acct:
                acct.used_credit -= amount
                acct.used_credit = max(acct.used_credit, Decimal("0.00"))
                acct.save()

            order.pending_amount -= amount
            order.pending_amount = max(order.pending_amount, Decimal("0.00"))
            order.save()

            # 4??? Update partial/full status
            if credit_payment.remaining_amount <= 0:
                credit_payment.is_partial = False
                credit_payment.save()

        messages.success(request, "Repayment updated successfully!")
        return redirect("credit_list")

    return render(request, "credit_repayment_edit.html", {
        "repayment": repayment,
        "credit_payment": credit_payment,
        "order": order,
    })



def credit_delete(request, pk):
    payment = get_object_or_404(CreditPayment, pk=pk)
    payment.delete()
    messages.success(request, "Credit payment deleted successfully.")
    return redirect("credit_list")




from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.utils import timezone
from collections import defaultdict
from decimal import Decimal
from datetime import datetime, timedelta


from collections import defaultdict
from decimal import Decimal
from datetime import datetime, timedelta
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.utils import timezone

@login_required
def full_report_view(request):
    user = request.user
    registration = Registration.objects.filter(user=user).first()
    today = timezone.localdate()

    # ------------------ DATE FILTERS ------------------
    selected_filter = request.GET.get("filter", "today")
    start_date_str = request.GET.get("start")
    end_date_str = request.GET.get("end")

    if selected_filter == "today":
        start = end = today
    elif selected_filter == "week":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
    elif selected_filter == "month":
        start = today.replace(day=1)
        end = today
    elif selected_filter == "year":
        start = today.replace(month=1, day=1)
        end = today
    elif selected_filter == "custom" and start_date_str and end_date_str:
        start = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        end = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    else:
        start = end = today

    # ------------------ PRODUCTS / CATEGORIES / EMPLOYEES ------------------
    total_products = Product.objects.filter(
        created_by=user,
        created_at__date__gte=start,
        created_at__date__lte=end
    ).count()

    total_categories = Category.objects.count()

    total_employees = StaffProfile.objects.filter(
        registration=registration
    ).count() if registration else 0

    # ------------------ ORDERS ------------------
    filtered_orders = Order.objects.filter(
        created_by=user,
        created_at__date__gte=start,
        created_at__date__lte=end
    )
    filtered_orders_count = filtered_orders.count()

    # ------------------ TOTAL SALES ------------------
    total_sales = sum(
        Decimal(sum(item.subtotal for item in order.items.all()) +
        order.cgst_amount + order.sgst_amount +
        order.service_charge - order.discount +
        order.round_off) for order in filtered_orders
    )

    # ------------------ DAILY BALANCES ------------------

    # ------------------ CASH TOTALS ------------------
    cash_order_total = CashPayment.objects.filter(
        order__in=filtered_orders
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    cashin_total = CashIn.objects.filter(
        user=user, payment_type="cash",
        created_at__date__gte=start,
        created_at__date__lte=end
    ).aggregate(total=Sum("unit_amount"))["total"] or Decimal("0.00")

    cashout_total = CashOut.objects.filter(
        user=user, payment_type="cash",
        created_at__date__gte=start,
        created_at__date__lte=end
    ).aggregate(total=Sum("unit_amount"))["total"] or Decimal("0.00")

    cash_total = cash_order_total + cashin_total - cashout_total

    # ------------------ UPI TOTALS ------------------
    upi_apps = ["GPAY", "PHONEPE", "PAYTM"]
    upi_totals = {app: Decimal("0.00") for app in upi_apps}

    for p in UPIPayment.objects.filter(order__in=filtered_orders):
        app = (p.upi_app or "").upper()
        if app in upi_totals: upi_totals[app] += p.amount

    for p in CashIn.objects.filter(
        user=user, payment_type="upi",
        created_at__date__gte=start, created_at__date__lte=end
    ):
        app = (p.upi_app or "").upper()
        if app in upi_totals: upi_totals[app] += p.unit_amount

    for p in CashOut.objects.filter(
        user=user, payment_type="upi",
        created_at__date__gte=start, created_at__date__lte=end
    ):
        app = (p.upi_app or "").upper()
        if app in upi_totals: upi_totals[app] -= p.unit_amount

    # ------------------ CARD TOTALS ------------------
    card_banks = ["AXIS", "HDFC", "ICICI", "SBI"]
    card_totals = {bank: Decimal("0.00") for bank in card_banks}

    for p in CardPayment.objects.filter(order__in=filtered_orders):
        bank = (p.card_type or "").upper()
        if bank in card_totals: card_totals[bank] += p.amount

    for p in CashIn.objects.filter(
        user=user, payment_type="card",
        created_at__date__gte=start, created_at__date__lte=end
    ):
        bank = (p.card_type or "").upper()
        if bank in card_totals: card_totals[bank] += p.unit_amount

    for p in CashOut.objects.filter(
        user=user, payment_type="card",
        created_at__date__gte=start, created_at__date__lte=end
    ):
        bank = (p.card_type or "").upper()
        if bank in card_totals: card_totals[bank] -= p.unit_amount

    # ------------------ CREDIT TOTALS ------------------
    credit_total = sum(p.amount for p in CreditPayment.objects.filter(order__in=filtered_orders))
    credit_repayment_total = sum(p.amount for p in CreditRepayment.objects.filter(order__in=filtered_orders))
    pending_total = total_sales - credit_repayment_total
    current_overall_credit = credit_total - credit_repayment_total

    # ------------------ CHART DATA ------------------
    grouped_orders = defaultdict(Decimal)
    for order in filtered_orders.order_by("created_at"):
        items_total = sum(i.subtotal for i in order.items.all())
        order_total = items_total + order.cgst_amount + order.sgst_amount + order.service_charge - order.discount + order.round_off
        grouped_orders[order.created_at.date()] += Decimal(order_total)

    orders_trend = [{"date": str(k), "amount": float(v)} for k, v in grouped_orders.items()]

    grouped_cash_flow = defaultdict(lambda: {"cash_in": Decimal(0), "cash_out": Decimal(0)})

    cash_flow_trend = [
        {"date": str(k), "cash_in": float(v["cash_in"]), "cash_out": float(v["cash_out"])}
        for k, v in grouped_cash_flow.items()
    ]

    # ------------------ CONTEXT ------------------
    context = {
        "bok": registration,
        "selected_filter": selected_filter,
        "start_date": start,
        "end_date": end,

        "total_products": total_products,
        "total_categories": total_categories,
        "total_employees": total_employees,

        "filtered_orders_count": filtered_orders_count,
        "total_sales": float(total_sales),


        "cash_total": float(cash_total),
        "cashin_total": float(cashin_total),
        "cashout_total": float(cashout_total),

        "upi_total": float(sum(upi_totals.values())),
        "gpay_total": float(upi_totals["GPAY"]),
        "phonepe_total": float(upi_totals["PHONEPE"]),
        "paytm_total": float(upi_totals["PAYTM"]),

        "card_totals": {k: float(v) for k, v in card_totals.items()},

        "credit_total": float(credit_total),
        "pending_total": float(pending_total),
        "current_overall_credit": float(current_overall_credit),
        "credit_repayment_total": float(credit_repayment_total),

        "orders_trend": orders_trend,
        "cash_flow_trend": cash_flow_trend,
    }

    return render(request, "full_report.html", context)




from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required


@login_required
@require_POST
def delete_balance_view(request, pk):
    balance = get_object_or_404(DailyBalance, pk=pk)
    balance.delete()
    return JsonResponse({'success': True, 'id': pk})








from decimal import Decimal
from django.db.models import Sum
from django.shortcuts import render, redirect
from django.utils import timezone
from django.contrib.auth.decorators import login_required

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from decimal import Decimal
from decimal import Decimal
from django.db.models import Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone







from collections import defaultdict
from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Sum
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from decimal import Decimal
from datetime import datetime, timedelta
from collections import defaultdict
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db.models import Sum

from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import render, get_object_or_404

@login_required
def daily_collection_statement(request):
    user = request.user
    registration = Registration.objects.filter(user=user).first()
    today = timezone.localdate()

    # ------------------ DATE FILTERS ------------------
    selected_filter = request.GET.get("filter", "today")
    start_date_str = request.GET.get("start")
    end_date_str = request.GET.get("end")

    if selected_filter == "today":
        start = end = today
    elif selected_filter == "week":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
    elif selected_filter == "month":
        start = today.replace(day=1)
        end = today
    elif selected_filter == "year":
        start = today.replace(month=1, day=1)
        end = today
    elif selected_filter == "custom" and start_date_str and end_date_str:
        start = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        end = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    else:
        start = end = today

    # ------------------ PRODUCTS / CATEGORIES / EMPLOYEES ------------------
    total_products = Product.objects.filter(
        created_by=user,
        created_at__date__gte=start,
        created_at__date__lte=end
    ).count()

    total_categories = Category.objects.count()

    total_employees = StaffProfile.objects.filter(
        registration=registration
    ).count() if registration else 0

    # ------------------ ORDERS ------------------
    filtered_orders = Order.objects.filter(
        created_by=user,
        created_at__date__gte=start,
        created_at__date__lte=end
    )
    filtered_orders_count = filtered_orders.count()

    # ------------------ TOTAL SALES ------------------
    total_sales = sum(
        Decimal(sum(item.subtotal for item in order.items.all()) +
        order.cgst_amount + order.sgst_amount +
        order.service_charge - order.discount +
        order.round_off) for order in filtered_orders
    )

    # ------------------ DAILY BALANCES ------------------

    # ------------------ CASH TOTALS ------------------
    cash_order_total = CashPayment.objects.filter(
        order__in=filtered_orders
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    cashin_total = CashIn.objects.filter(
        user=user, payment_type="cash",
        created_at__date__gte=start,
        created_at__date__lte=end
    ).aggregate(total=Sum("unit_amount"))["total"] or Decimal("0.00")

    cashout_total = CashOut.objects.filter(
        user=user, payment_type="cash",
        created_at__date__gte=start,
        created_at__date__lte=end
    ).aggregate(total=Sum("unit_amount"))["total"] or Decimal("0.00")

    cash_total = cash_order_total + cashin_total - cashout_total

    # ------------------ UPI TOTALS ------------------
    upi_apps = ["GPAY", "PHONEPE", "PAYTM"]
    upi_totals = {app: Decimal("0.00") for app in upi_apps}

    for p in UPIPayment.objects.filter(order__in=filtered_orders):
        app = (p.upi_app or "").upper()
        if app in upi_totals: upi_totals[app] += p.amount

    for p in CashIn.objects.filter(
        user=user, payment_type="upi",
        created_at__date__gte=start, created_at__date__lte=end
    ):
        app = (p.upi_app or "").upper()
        if app in upi_totals: upi_totals[app] += p.unit_amount

    for p in CashOut.objects.filter(
        user=user, payment_type="upi",
        created_at__date__gte=start, created_at__date__lte=end
    ):
        app = (p.upi_app or "").upper()
        if app in upi_totals: upi_totals[app] -= p.unit_amount

    # ------------------ CARD TOTALS ------------------
    card_banks = ["AXIS", "HDFC", "ICICI", "SBI"]
    card_totals = {bank: Decimal("0.00") for bank in card_banks}

    for p in CardPayment.objects.filter(order__in=filtered_orders):
        bank = (p.card_type or "").upper()
        if bank in card_totals: card_totals[bank] += p.amount

    for p in CashIn.objects.filter(
        user=user, payment_type="card",
        created_at__date__gte=start, created_at__date__lte=end
    ):
        bank = (p.card_type or "").upper()
        if bank in card_totals: card_totals[bank] += p.unit_amount

    for p in CashOut.objects.filter(
        user=user, payment_type="card",
        created_at__date__gte=start, created_at__date__lte=end
    ):
        bank = (p.card_type or "").upper()
        if bank in card_totals: card_totals[bank] -= p.unit_amount

    # ------------------ CREDIT TOTALS ------------------
    credit_total = sum(p.amount for p in CreditPayment.objects.filter(order__in=filtered_orders))
    credit_repayment_total = sum(p.amount for p in CreditRepayment.objects.filter(order__in=filtered_orders))
    pending_total = total_sales - credit_repayment_total
    current_overall_credit = credit_total - credit_repayment_total

    # ------------------ CHART DATA ------------------
    grouped_orders = defaultdict(Decimal)
    for order in filtered_orders.order_by("created_at"):
        items_total = sum(i.subtotal for i in order.items.all())
        order_total = items_total + order.cgst_amount + order.sgst_amount + order.service_charge - order.discount + order.round_off
        grouped_orders[order.created_at.date()] += Decimal(order_total)

    orders_trend = [{"date": str(k), "amount": float(v)} for k, v in grouped_orders.items()]

    grouped_cash_flow = defaultdict(lambda: {"cash_in": Decimal(0), "cash_out": Decimal(0)})

    cash_flow_trend = [
        {"date": str(k), "cash_in": float(v["cash_in"]), "cash_out": float(v["cash_out"])}
        for k, v in grouped_cash_flow.items()
    ]

    # ------------------ CONTEXT ------------------
    context = {
        "bok": registration,
        "selected_filter": selected_filter,
        "start_date": start,
        "end_date": end,

        "total_products": total_products,
        "total_categories": total_categories,
        "total_employees": total_employees,

        "filtered_orders_count": filtered_orders_count,
        "total_sales": float(total_sales),


        "cash_total": float(cash_total),
        "cashin_total": float(cashin_total),
        "cashout_total": float(cashout_total),

        "upi_total": float(sum(upi_totals.values())),
        "gpay_total": float(upi_totals["GPAY"]),
        "phonepe_total": float(upi_totals["PHONEPE"]),
        "paytm_total": float(upi_totals["PAYTM"]),

        "card_totals": {k: float(v) for k, v in card_totals.items()},

        "credit_total": float(credit_total),
        "pending_total": float(pending_total),
        "current_overall_credit": float(current_overall_credit),
        "credit_repayment_total": float(credit_repayment_total),

        "orders_trend": orders_trend,
        "cash_flow_trend": cash_flow_trend,
    }

    return render(request, "daily_collection_statement.html", context)




from decimal import Decimal
from datetime import datetime
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.urls import reverse


@login_required
def close_shift_view(request):
    bok = Registration.objects.get(id=request.session['logg'])
    user = request.user

    # -------------------------------
    # Manual date selection
    # -------------------------------
    selected_date_str = request.GET.get("date") or request.POST.get("date")
    if selected_date_str:
        try:
            selected_date = datetime.strptime(selected_date_str, "%Y-%m-%d").date()
        except:
            selected_date = timezone.localdate()
    else:
        selected_date = timezone.localdate()

    denominations_list = [500, 200, 100, 50, 20, 10, 5, 1]

    # -------------------------------
    # Determine shift number
    # -------------------------------
    last_shift = DailyBalance.objects.filter(user=user, date=selected_date) \
                                     .order_by("-shift_number").first()

    shift_number = last_shift.shift_number + 1 if last_shift else 1

    # -------------------------------
    # Compute opening balance + today's totals
    # -------------------------------
    if last_shift and last_shift.is_closed:
        # New shift ? always start with 0 (as you requested)
        initial_opening_balance = Decimal("0.00")

        # Get cash movements AFTER previous shift closed
        cash_payments = CashPayment.objects.filter(created_at__gt=last_shift.created_at)
        cash_in = CashIn.objects.filter(created_at__gt=last_shift.created_at)
        cash_out = CashOut.objects.filter(created_at__gt=last_shift.created_at)

    else:
        # First shift of the day ? start with 0
        initial_opening_balance = Decimal("0.00")

        cash_payments = CashPayment.objects.filter(order__created_at__date=selected_date)
        cash_in = CashIn.objects.filter(created_at__date=selected_date)
        cash_out = CashOut.objects.filter(created_at__date=selected_date)

    # Totals
    cash_total = sum((p.amount for p in cash_payments), Decimal("0.00"))
    cashin_total = sum((c.unit_amount for c in cash_in), Decimal("0.00"))
    cashout_total = sum((c.unit_amount for c in cash_out), Decimal("0.00"))

    # Expected system balance for POST form initial value
    expected_closing_balance = initial_opening_balance + cash_total + cashin_total - cashout_total

    # -------------------------------
    # POST ? Save shift
    # -------------------------------
    if request.method == "POST":

        def get_dec(key):
            try:
                return Decimal(request.POST.get(key, "0") or "0")
            except:
                return Decimal("0")

        closing_balance = get_dec("closing_balance")
        note = request.POST.get("note", "").strip()

        # Denominations
        denomination_total = Decimal("0.00")
        denomination_counts = {}

        for denom in denominations_list:
            key = f"denomination_{denom}"
            count = int(request.POST.get(key, "0") or 0)

            if count > 0:
                denomination_counts[denom] = count
                denomination_total += Decimal(denom) * count

        # Difference ? excess / short
        balance_difference = denomination_total - closing_balance
        excess = balance_difference if balance_difference > 0 else Decimal("0.00")
        short = -balance_difference if balance_difference < 0 else Decimal("0.00")

        # Save shift entry
        shift = DailyBalance.objects.create(
            user=user,
            date=selected_date,
            shift_number=shift_number,
            opening_balance=initial_opening_balance,
            cash_in=cashin_total,
            cash_out=cashout_total,
            system_cash_total=cash_total,
            total_cash=closing_balance,
            closing_balance=closing_balance,
            denomination_total=denomination_total,
            balance_difference=balance_difference,
            excess=excess,
            short=short,
            note=note,
            is_closed=True,
        )

        # Save denominations
        for denom, count in denomination_counts.items():
            Denomination.objects.create(
                shift=shift,
                value=denom,
                count=count,
            )
        messages.success(request, "Shift closed successfully!")
        # Redirect with same date to show next shift
        return redirect("pos_view")

    # -------------------------------
    # GET ? Render form
    # -------------------------------
    context = {
        "selected_date": selected_date,
        "shift_number": shift_number,
        "opening_balance": initial_opening_balance,
        "new_cash_total": cash_total,
        "cashin_total": cashin_total,
        "cashout_total": cashout_total,
        "denominations": denominations_list,
        "closing_balance": expected_closing_balance,
        "bok":bok,
    }

    return render(request, "close_shift.html", context)


from calendar import monthrange
from datetime import datetime, date, timedelta
from django.utils import timezone
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def shift_history_view(request):
    user = request.user
    bok = Registration.objects.get(id=request.session['logg'])

    filter_type = request.GET.get("filter", "daily")
    today = timezone.localdate()

    # ----------------------------------------
    #               DATE FILTER
    # ----------------------------------------
    try:
        if filter_type == "daily":
            selected_date = request.GET.get("date", str(today))
            start = end = datetime.strptime(selected_date, "%Y-%m-%d").date()

        elif filter_type == "weekly":
            week_date = request.GET.get("week_date", str(today))
            d = datetime.strptime(week_date, "%Y-%m-%d").date()
            start = d - timedelta(days=d.weekday())  # Monday
            end = start + timedelta(days=6)

        elif filter_type == "monthly":
            month = request.GET.get("month", today.strftime("%Y-%m"))
            year, month_num = map(int, month.split("-"))
            start = date(year, month_num, 1)
            end = date(year, month_num, monthrange(year, month_num)[1])

        elif filter_type == "yearly":
            year = int(request.GET.get("year", today.year))
            start = date(year, 1, 1)
            end = date(year, 12, 31)

        elif filter_type == "custom":
            s = request.GET.get("start_date")
            e = request.GET.get("end_date")
            if s and e:
                start = datetime.strptime(s, "%Y-%m-%d").date()
                end = datetime.strptime(e, "%Y-%m-%d").date()
            else:
                start = end = today

        else:
            start = end = today

    except Exception:
        # fallback if user enters invalid date
        start = end = today

    # ----------------------------------------
    #           FETCH SHIFTS (ORDERED)
    # ----------------------------------------
    shifts = DailyBalance.objects.filter(
        user=user,
        date__range=[start, end]
    ).order_by("-date", "-shift_number")  # LATEST FIRST

    # ----------------------------------------
    #           BUILD SHIFT DATA
    # ----------------------------------------
    shift_data = []
    for shift in shifts:
        denominations_qs = Denomination.objects.filter(
            shift=shift
        ).order_by("-value")  # Highest denomination first

        denominations = [
            {
                "value": d.value,
                "count": d.count,
                "total": d.value * d.count
            }
            for d in denominations_qs
        ]

        shift_data.append({
            "shift": shift,
            "denominations": denominations,
            "cash_total": shift.system_cash_total,
            "cash_in": shift.cash_in,
            "cash_out": shift.cash_out,
            "closing_balance": shift.closing_balance,
            "denomination_total": shift.denomination_total,
            "difference": shift.balance_difference,
            "excess": shift.excess,
            "short": shift.short,
        })

    # ----------------------------------------
    #               CONTEXT
    # ----------------------------------------
    context = {
        "bok": bok,
        "filter_type": filter_type,
        "start": start,
        "end": end,
        "shift_data": shift_data,
        "today": today,
    }

    return render(request, "shift_history.html", context)

from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.urls import reverse


@login_required
def edit_shift(request, shift_id):
    user = request.user

    # Logged-in staff user
    bok = Registration.objects.get(id=request.session.get("logg"))

    # Fetch shift for the logged-in user only
    shift = get_object_or_404(DailyBalance, id=shift_id, user=user)

    denominations_list = [500, 200, 100, 50, 20, 10, 5, 1]

    # Existing denomination entries
    existing = {d.value: d.count for d in Denomination.objects.filter(shift=shift)}

    if request.method == "POST":

        # Safe Decimal Getter
        def get_decimal(field_name):
            value = request.POST.get(field_name, "").strip()
            try:
                return Decimal(value) if value else Decimal("0.00")
            except:
                return Decimal("0.00")

        closing_balance = get_decimal("closing_balance")
        note = request.POST.get("note", "").strip()
        selected_date = request.POST.get("selected_date")
        if selected_date:
            shift.date = selected_date  # Update shift date

        denomination_total = Decimal("0.00")
        denomination_counts = {}

        # Read denomination counts
        for denom in denominations_list:
            field = f"denomination_{denom}"
            try:
                count = int(request.POST.get(field, 0))
            except:
                count = 0

            if count > 0:
                denomination_counts[denom] = count
                denomination_total += Decimal(denom) * count

        # Difference = counted cash - closing balance
        balance_difference = denomination_total - closing_balance
        excess = balance_difference if balance_difference > 0 else Decimal("0.00")
        short = -balance_difference if balance_difference < 0 else Decimal("0.00")

        # Save shift
        shift.closing_balance = closing_balance
        shift.denomination_total = denomination_total
        shift.balance_difference = balance_difference
        shift.excess = excess
        shift.short = short
        shift.note = note
        shift.save()

        # Replace Denomination data
        Denomination.objects.filter(shift=shift).delete()
        for denom, count in denomination_counts.items():
            Denomination.objects.create(
                shift=shift,
                value=denom,
                count=count
            )

        return redirect(reverse("shift_history_view") + f"?date={shift.date}")

    # GET request � load form
    context = {
        "bok": bok,
        "shift": shift,
        "denominations": denominations_list,
        "existing": existing,
        "shift_number": shift.shift_number,
        "opening_balance": shift.opening_balance,
    }
    return render(request, "edit_shift.html", context)


@login_required
def delete_shift(request, shift_id):
    user = request.user

    shift = get_object_or_404(DailyBalance, id=shift_id, user=user)
    selected_date = shift.date

    # Delete denomination rows
    Denomination.objects.filter(shift=shift).delete()

    # Delete shift
    shift.delete()

    return redirect(reverse("shift_history_view") + f"?date={selected_date}")


@login_required
def category_supplier_add(request):
    bok = Registration.objects.get(id=request.session['logg'])
    has_new_orders = Order.objects.filter(is_new=True).exists()

    if request.method == 'POST':
        name = request.POST.get('name')
        image = request.FILES.get('image')
        is_available = bool(request.POST.get('is_available'))

        CategorySupplier.objects.create(
            name=name,
            image=image,
            is_available=is_available,
            created_by=bok   # ? Correct instance
        )

        messages.success(request, 'Category Supplier added successfully!')
        return redirect('category_supplier_list')

    return render(request, 'category_supplier_form.html', {
        'bok': bok,
        'has_new_orders': has_new_orders,
    })
@login_required
def category_supplier_edit(request, pk):
    bok = Registration.objects.get(id=request.session['logg'])

    # Correct: Find category only owned by the logged-in Registration user
    category_supplier = get_object_or_404(CategorySupplier, pk=pk, created_by=bok)

    has_new_orders = Order.objects.filter(is_new=True).exists()

    if request.method == 'POST':
        category_supplier.name = request.POST.get('name')

        # Update image only if a new one is uploaded
        if request.FILES.get('image'):
            category_supplier.image = request.FILES['image']

        category_supplier.is_available = bool(request.POST.get('is_available'))

        category_supplier.save()
        messages.success(request, 'Supplier Category updated successfully!')
        return redirect('category_supplier_list')

    return render(request, 'category_supplier_form.html', {
        'category_supplier': category_supplier,
        'bok': bok,
        'has_new_orders': has_new_orders
    })


@login_required
def category_supplier_delete(request, pk):
    registration = get_object_or_404(Registration, user=request.user)

    category_supplier = get_object_or_404(
        CategorySupplier,
        pk=pk,
        created_by=registration
    )

    category_supplier.delete()
    messages.warning(request, 'Supplier Category deleted!')
    return redirect('category_supplier_list')

@login_required
def category_supplier_list(request):
    # Logged-in Registration user
    bok = Registration.objects.get(id=request.session['logg'])

    # Get all categories created by this Registration user
    categories_qs = CategorySupplier.objects.filter(created_by=bok)

    # Search filter
    search_query = request.GET.get('search', '').strip()
    if search_query:
        categories_qs = categories_qs.filter(name__icontains=search_query)

    # Per-page options
    per_page_options = [10, 25, 50, 100]
    per_page = request.GET.get('per_page', 10)

    try:
        per_page = int(per_page)
        if per_page not in per_page_options:
            per_page = 10
    except ValueError:
        per_page = 10

    # Pagination
    paginator = Paginator(categories_qs.order_by('name'), per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Check for new orders
    has_new_orders = Order.objects.filter(is_new=True).exists()

    return render(request, 'category_supplier_list.html', {
        'categories': page_obj,
        'per_page': per_page,
        'per_page_options': per_page_options,
        'search_query': search_query,
        'bok': bok,
        'has_new_orders': has_new_orders,
        'paginator': paginator,
        'page_number': page_number,
    })

@login_required
def product_supplier_list(request):
    # Logged-in registration user
    bok = Registration.objects.get(id=request.session.get('logg'))
    has_new_orders = Order.objects.filter(is_new=True).exists()

    # Filter categories belonging to this supplier user
    categories = CategorySupplier.objects.filter(created_by=bok)

    # GET filters
    category_id = request.GET.get('category')
    search_query = request.GET.get('search', '').strip()
    per_page_options = [10, 25, 50, 100]

    # Per page
    per_page = request.GET.get('per_page', 10)
    try:
        per_page = int(per_page)
        if per_page not in per_page_options:
            per_page = 10
    except:
        per_page = 10

    # Base queryset: all products created by logged-in Registration user
    product_suppliers = ProductSupplier.objects.filter(created_by=bok)

    # Filter by category
    if category_id and category_id.isdigit():
        product_suppliers = product_suppliers.filter(category_supplier_id=category_id)

    # Search filter
    if search_query:
        product_suppliers = product_suppliers.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    # Pagination
    paginator = Paginator(product_suppliers.order_by('name'), per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'product_supplier_list.html', {
        'product_suppliers': page_obj,
        'categories': categories,
        'selected_category': int(category_id) if category_id and category_id.isdigit() else None,
        'per_page': per_page,
        'per_page_options': per_page_options,
        'search_query': search_query,
        'bok': bok,
        'has_new_orders': has_new_orders,
        'paginator': paginator,
        'page_number': page_number,
    })
@login_required
def product_supplier_add(request):
    # Get logged-in registration
    try:
        bok = Registration.objects.get(id=request.session['logg'])
    except Registration.DoesNotExist:
        messages.error(request, "User session expired. Please log in again.")
        return redirect('login')

    # Correct: filter categories created by this Registration user
    categories = CategorySupplier.objects.filter(created_by=bok)

    has_new_orders = Order.objects.filter(is_new=True).exists()

    if request.method == 'POST':

        name = request.POST.get('name')
        price = request.POST.get('price')
        stock = request.POST.get('stock', 0)
        description = request.POST.get('description')
        category_id = request.POST.get('category_supplier')
        image = request.FILES.get('image')
        is_available = bool(request.POST.get('is_available'))

        # Required validation
        if not all([name, price, category_id]):
            messages.error(request, "Please fill all required fields.")
            return redirect('product_supplier_add')

        # Convert price & stock
        try:
            price_value = float(price)
            stock_value = int(stock)
        except ValueError:
            messages.error(request, "Invalid number format for price or stock.")
            return redirect('product_supplier_add')

        # Save product
        ProductSupplier.objects.create(
            name=name,
            price=price_value,
            stock=stock_value,
            description=description,
            category_supplier_id=category_id,
            image=image,
            is_available=is_available,
            created_by=bok,  # IMPORTANT: correct model instance
        )

        messages.success(request, "? Product Supplier added successfully!")
        return redirect('product_supplier_list')

    return render(request, 'product_supplier_form.html', {
        'categories': categories,
        'bok': bok,
        'has_new_orders': has_new_orders,
    })

@login_required
def product_supplier_edit(request, pk):
    try:
        bok = Registration.objects.get(id=request.session['logg'])
    except Registration.DoesNotExist:
        messages.error(request, "User session expired. Please log in again.")
        return redirect('login')

    # Correct model + correct owner check (Registration, not User)
    item = get_object_or_404(ProductSupplier, pk=pk, created_by=bok)

    # Categories belonging to logged-in Registration user
    categories = CategorySupplier.objects.filter(created_by=bok)

    has_new_orders = Order.objects.filter(is_new=True).exists()

    if request.method == 'POST':
        name = request.POST.get('name')
        price = request.POST.get('price')
        stock = request.POST.get('stock', 0)
        description = request.POST.get('description')
        category_id = request.POST.get('category_supplier')
        is_available = bool(request.POST.get('is_available'))

        # Required validation
        if not all([name, price, category_id]):
            messages.error(request, "Please fill all required fields.")
            return redirect('product_supplier_edit', pk=pk)

        # Convert price/stock safely
        try:
            item.price = float(price)
            item.stock = int(stock)
        except ValueError:
            messages.error(request, "Invalid number format for price or stock.")
            return redirect('product_supplier_edit', pk=pk)

        # Update fields
        item.name = name
        item.description = description
        item.category_supplier_id = category_id
        item.is_available = is_available

        # Update image if uploaded
        if request.FILES.get('image'):
            item.image = request.FILES['image']

        item.save()

        messages.success(request, "? Product Supplier updated successfully!")
        return redirect('product_supplier_list')

    return render(request, 'product_supplier_form.html', {
        'product_supplier': item,
        'categories': categories,
        'bok': bok,
        'has_new_orders': has_new_orders,
    })



@login_required
def product_supplier_delete(request, pk):
    registration = Registration.objects.get(user=request.user)

    item = get_object_or_404(
        ProductSupplier,
        pk=pk,
        created_by=registration
    )

    item.delete()
    messages.warning(request, "Product supplier deleted!")
    return redirect('product_supplier_list')







from django.db.models import Min


@login_required
def pos_view_supplier(request, order_id=None):
    user = request.user

    # ---------------- USER SESSION ----------------
    bok = get_object_or_404(Registration, id=request.session.get("logg"))

    # ---------------- BASIC DATA ----------------
    cat_ids = Category.objects.values('name').annotate(id=Min('id')).values_list('id', flat=True)
    categories = Category.objects.filter(id__in=cat_ids)

    prod_ids = Product.objects.values('name').annotate(id=Min('id')).values_list('id', flat=True)
    products = Product.objects.filter(id__in=prod_ids)

    gst_setting = GSTSetting.objects.first()
    credit_accounts = Customer.objects.all()

    has_new_orders = Order.objects.filter(created_by=user, is_new=True).exists()

    # ---------------- ORDER DATA CONTAINER ----------------
    order_data = None
    order = None

    # ---------------- LOAD EXISTING ORDER ----------------
    if order_id:
        order = get_object_or_404(Order, id=order_id, created_by=user)

        # === CART ITEMS ===
        cart = []
        for item in order.items.all():
            cart.append({
                "id": item.product.id,
                "name": item.product.name,
                "price": float(item.price),
                "qty": item.quantity,
                "subtotal": float(item.subtotal),
                "stock": item.product.stock,
                "hsn": item.product.hsn_code if hasattr(item.product, "hsn_code") else "",
                "tax_rate": float(item.product.tax_rate) if hasattr(item.product, "tax_rate") else 0,
            })

        # === PAYMENTS ===
        payments = []
        for p in order.all_payments():

            # CASH
            if isinstance(p, CashPayment):
                payments.append({
                    "method": "CASH",
                    "amount": float(p.amount),
                    "is_partial": getattr(p, "is_partial", False)
                })

            # CARD
            elif isinstance(p, CardPayment):
                payments.append({
                    "method": "CARD",
                    "amount": float(p.amount),
                    "card_type": p.card_type,
                })

            # UPI
            elif isinstance(p, UPIPayment):
                payments.append({
                    "method": "UPI",
                    "amount": float(p.amount),
                    "upi_app": p.upi_app,
                })

            # CREDIT
            elif isinstance(p, CreditPayment):
                payments.append({
                    "method": "CREDIT",
                    "amount": float(p.amount),
                    "credit_account_id": p.credit_account.id if p.credit_account else None,
                    "credit_name": p.credit_account.customer.name if p.credit_account else "",
                    "is_partial": getattr(p, "is_partial", False)
                })

        # === FINAL ORDER DATA ===
        order_data = {
            "id": order.id,
            "token_no": order.token_no,

            # CUSTOMER INFO (FULL)
            "customer": {
                "id": order.customer.id if order.customer else None,
                "name": order.customer.name if order.customer else "Walk-in",
                "contact": order.customer.contact if order.customer else "",
                "email": order.customer.email if order.customer else "",
                "address": order.customer.address if order.customer else "",
            },

            # CART + AMOUNTS
            "cart": cart,
            "subtotal": float(order.subtotal),
            "discount": float(order.discount),
            "service_charge": float(order.service_charge),
            "round_off": float(order.round_off),

            # GST
            "gst_enabled": order.gst_enabled,
            "sgst": float(order.sgst_amount),
            "cgst": float(order.cgst_amount),
            "gst_percentage": float(gst_setting.gst_percentage) if gst_setting else 0,
            "gst_total": float(order.sgst_amount + order.cgst_amount),

            # TOTALS
            "total": float(order.grand_total),
            "pending_amount": float(order.pending_amount),
            "payment_method": order.payment_method,

            # PAYMENTS
            "payments": payments,
        }

    # ---------------- DAILY BALANCE ----------------

    # ---------------- CONTEXT ----------------
    context = {
        "order": order,
        "categories": categories,
        "products": products,
        "credit_accounts": credit_accounts,
        "gst_setting": gst_setting,
        "bok": bok,
        "has_new_orders": has_new_orders,
        "order_data": json.dumps(order_data) if order_data else None,

    }

    return render(request, "pos_view_supplier.html", context)

@login_required
def product_list(request):
    # Logged-in user
    bok = Registration.objects.get(id=request.session.get('logg'))
    has_new_orders = Order.objects.filter(is_new=True).exists()

    # Filter lists
    categories = Category.objects.filter(created_by=request.user)
    registration_users = Registration.objects.all()

    # Selected values
    category_id = request.GET.get('category')
    search_query = request.GET.get('search', '').strip()
    registration_id = request.GET.get('registration')

    # Entries per page
    per_page_options = [10, 25, 50, 100]
    per_page = request.GET.get('per_page', 10)
    try:
        per_page = int(per_page)
        if per_page not in per_page_options:
            per_page = 10
    except ValueError:
        per_page = 10

    # ---------------------------
    # BASE QUERYSET
    # ---------------------------
    products = Product.objects.filter(created_by=request.user)

    # FILTER: category
    if category_id:
        products = products.filter(category_id=category_id)

    # FILTER: search
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    # FILTER: registration user
    if registration_id:
        products = products.filter(registration_id=registration_id)

    # Pagination
    paginator = Paginator(products.order_by('name'), per_page)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'products': page_obj,
        'categories': categories,
        'registration_users': registration_users,
        'selected_category': int(category_id) if category_id else None,
        'selected_registration': int(registration_id) if registration_id else None,
        'per_page': per_page,
        'per_page_options': per_page_options,
        'search_query': search_query,
        'bok': bok,
        'has_new_orders': has_new_orders,
        'paginator': paginator,
        'page_number': page_number,
    }

    return render(request, 'product_list.html', context)


@login_required
def supplier_product_add(request):
    # Get all users and available categories
    users = Registration.objects.all()
    categories = CategorySupplier.objects.filter(is_available=True)

    # Optional pre-selection from GET params
    selected_user_id = request.GET.get("user")
    selected_category_id = request.GET.get("category")

    if request.method == "POST":
        # Get POST data safely
        user_id = request.POST.get("created_by")
        category_supplier_id = request.POST.get("category_supplier")
        name = request.POST.get("name", "").strip()
        price = request.POST.get("price") or 0
        stock = request.POST.get("stock") or 0
        description = request.POST.get("description", "").strip()
        hsn_code = request.POST.get("hsn_code", "").strip()
        tax_rate = request.POST.get("tax_rate") or 0
        image = request.FILES.get("image")

        # Validate required fields
        if not (user_id and category_supplier_id and name and price):
            messages.error(request, "Please fill all required fields.")
        else:
            # Create the product
            ProductSupplier.objects.create(
                created_by_id=user_id,
                category_supplier_id=category_supplier_id,
                name=name,
                price=price,
                stock=stock,
                description=description,
                hsn_code=hsn_code,
                tax_rate=tax_rate,
                image=image,
                is_available=True
            )
            messages.success(request, "Supplier Product Added Successfully")
            return redirect("supplier_product_list")

    # Render template with context
    context = {
        "users": users,
        "categories": categories,
        "selected_user_id": selected_user_id,
        "selected_category_id": selected_category_id,
    }
    return render(request, "supplier_product_add.html", context)

from django.contrib.auth.decorators import login_required
from django.db.models import Prefetch
from django.shortcuts import render

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Prefetch, Q
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Prefetch
from django.core.paginator import Paginator
from django.http import JsonResponse

@login_required
def supplier_product_list(request):
    bok = Registration.objects.get(id=request.session['logg'])
    logged_user = request.user
    users = Registration.objects.all()

    # GET params
    selected_user_id = request.GET.get("user")
    per_page = int(request.GET.get("per_page", 10))
    page_number = request.GET.get("page")
    search_q = request.GET.get("q", "").strip()

    # Default user = logged in user
    if not selected_user_id:
        selected_user_id = str(logged_user.id)

    # Prefetch items with product
    items_prefetch = Prefetch(
        "items",
        queryset=SupplierOrderItem.objects.select_related("product"),
    )

    # Base queryset
    orders = SupplierOrder.objects.select_related(
        "created_by"
    ).prefetch_related(
        items_prefetch
    ).order_by("-created_at")

    # Filter by user
    if selected_user_id.isdigit():
        orders = orders.filter(created_by_id=selected_user_id)

    # Search filter
    if search_q:
        orders = orders.filter(
            Q(items__product__name__icontains=search_q) |
            Q(created_by__First_name__icontains=search_q) |
            Q(payment_type__icontains=search_q)
        ).distinct()

    # Pagination
    paginator = Paginator(orders, per_page)
    products = paginator.get_page(page_number)

    context = {
        "users": users,
        "products": products,
        "selected_user_id": selected_user_id,
        "logged_user": logged_user,
        "per_page": per_page,
        "per_page_options": [10, 25, 50, 100],
        "bok":bok,
    }

    return render(request, "supplier_product_list.html", context)

@login_required
def supplier_product_list_all(request):
    bok = Registration.objects.get(id=request.session['logg'])
    # All users (for dropdown filter)
    users = Registration.objects.exclude(User_role__in=['supplier', 'staff', 'admin'])

    # GET params
    selected_user_id = request.GET.get("user")   # optional
    per_page = int(request.GET.get("per_page", 10))
    page_number = request.GET.get("page")
    search_q = request.GET.get("q", "").strip()

    # Prefetch order items + product
    items_prefetch = Prefetch(
        "items",
        queryset=SupplierOrderItem.objects.select_related("product"),
    )

    # Base queryset ? ALL ORDERS
    orders = SupplierOrder.objects.select_related(
        "created_by"
    ).prefetch_related(
        items_prefetch
    ).order_by("-created_at")

    # Filter by user ONLY if selected
    if selected_user_id and selected_user_id.isdigit():
        orders = orders.filter(created_by_id=selected_user_id)

    # Search filter
    if search_q:
        orders = orders.filter(
            Q(items__product__name__icontains=search_q) |
            Q(created_by__First_name__icontains=search_q) |
            Q(payment_type__icontains=search_q)
        ).distinct()

    # Pagination
    paginator = Paginator(orders, per_page)
    products = paginator.get_page(page_number)

    context = {
        "users": users,
        "products": products,
        "selected_user_id": selected_user_id,
        "per_page": per_page,
        "per_page_options": [10, 25, 50, 100],
        "search_q": search_q,
        "bok":bok,
    }

    return render(request, "supplier_product_list_all.html", context)
@login_required
def supplier_order_details_all(request, order_id):
    order = get_object_or_404(
        SupplierOrder.objects.prefetch_related("items__product"),
        id=order_id
    )

    items = []
    for item in order.items.all():
        items.append({
            "product_name": item.product.name if item.product else "Unknown",
            "quantity": item.quantity,
            "price": float(item.price),
            "subtotal": float(item.subtotal),
        })

    total = (
        float(order.total_amount)
        if hasattr(order, "total_amount") and order.total_amount
        else sum(i["subtotal"] for i in items)
    )

    data = {
        "id": order.id,
        "user": getattr(order.created_by, "First_name", "N/A"),
        "created_at": order.created_at.strftime("%d %b %Y � %I:%M %p"),
        "items": items,
        "total": total,
    }

    return JsonResponse(data)
@login_required
def supplier_order_details(request, order_id):
    order = get_object_or_404(SupplierOrder.objects.prefetch_related('items__product'), id=order_id)

    items = [
        {
            "product_name": item.product.name if item.product else "Unknown",
            "quantity": item.quantity,
            "price": float(item.price),
            "subtotal": float(item.subtotal),
        }
        for item in order.items.all()
    ]

    total = float(order.total_amount) if hasattr(order, 'total_amount') else sum(i['subtotal'] for i in items)

    data = {
        "id": order.id,
        "user": getattr(order.created_by, "First_name", "N/A"),
        "created_at": order.created_at.strftime("%d %b %Y � %I:%M %p"),
        "items": items,
        "total": total,
    }

    return JsonResponse(data)


from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.db import transaction

from .models import SupplierOrder, SupplierOrderItem, ProductSupplier
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.db.models import F

from .models import SupplierOrder, SupplierOrderItem, ProductSupplier


@login_required
@csrf_exempt
def supplier_order_delete(request, order_id):
    """
    Delete supplier order and RESTORE stock correctly
    """

    if request.method != "POST":
        return JsonResponse(
            {"status": "error", "message": "Invalid request method"},
            status=400
        )

    order = get_object_or_404(SupplierOrder, id=order_id)

    try:
        with transaction.atomic():

            # ? Lock order items to avoid race conditions
            items = SupplierOrderItem.objects.select_for_update().filter(order=order)

            if not items.exists():
                return JsonResponse(
                    {"status": "error", "message": "No items found for this order"},
                    status=400
                )

            # ? Restore stock using DB-level increment (IMPORTANT)
            for item in items:
                ProductSupplier.objects.filter(
                    id=item.product_id
                ).update(
                    stock=F('stock') + item.quantity
                )

            # ? Delete order (items auto-delete)
            order.delete()

        return JsonResponse({
            "status": "success",
            "message": "Order deleted and stock restored successfully"
        })

    except Exception as e:
        return JsonResponse(
            {"status": "error", "message": str(e)},
            status=500
        )

        
@login_required
def supplier_order_details(request, order_id):
    order = get_object_or_404(SupplierOrder.objects.prefetch_related('items__product'), id=order_id)

    items = [
        {
            "product_name": item.product.name if item.product else "Unknown",
            "quantity": item.quantity,
            "price": float(item.price or 0),
            "subtotal": float(item.quantity * (item.price or 0)),
        }
        for item in order.items.all()
    ]

    total = float(order.total_amount or sum(i['subtotal'] for i in items))

    data = {
        "id": order.id,
        "user": getattr(order.created_by, "First_name", "N/A"),
        "created_at": order.created_at.strftime("%d %b %Y � %I:%M %p"),
        "items": items,
        "total": total,
    }

    return JsonResponse(data)




import json
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone

@require_POST
@login_required
def api_checkout(request):

    try:
        payload = json.loads(request.body)
    except:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    supplier_id = payload.get('supplier_id')
    items = payload.get('items', [])
    payment_type = payload.get('payment_type')
    card_type = payload.get('card_type')
    upi_type = payload.get('upi_type')
    split_type = payload.get('split_type')

    if not supplier_id or not items or not payment_type:
        return JsonResponse({'error': 'Missing data'}, status=400)

    try:
        with transaction.atomic():

            subtotal = 0
            order_items = []

            for it in items:
                product = ProductSupplier.objects.select_for_update().get(
                    id=it['product_id'], is_available=True
                )

                qty = int(it['quantity'])
                price = float(it['price'])

                if product.stock < qty:
                    return JsonResponse({'error': f'Stock low for {product.name}'}, status=400)

                product.stock -= qty
                product.save()

                subtotal += qty * price
                order_items.append((product, qty, price))

            total = subtotal  # TAX REMOVED AS PER YOUR UI

            # ----------------------------
            # PAYMENT LOGIC
            # ----------------------------
            cash_amount = card_amount = upi_amount = credit_due = None

            if payment_type == 'cash':
                cash_amount = total

            elif payment_type == 'card':
                card_amount = total

            elif payment_type == 'upi':
                upi_amount = total

            elif payment_type == 'credit':
                credit_due = total

            elif payment_type == 'split':

                if split_type == 'cash_card':
                    cash_amount = total / 2
                    card_amount = total / 2

                elif split_type == 'cash_upi':
                    cash_amount = total / 2
                    upi_amount = total / 2

                elif split_type == 'card_upi':
                    card_amount = total / 2
                    upi_amount = total / 2

                elif split_type == 'cash_card_upi':
                    cash_amount = total / 3
                    card_amount = total / 3
                    upi_amount = total / 3

            order = SupplierOrder.objects.create(
                created_by_id=supplier_id,
                total_amount=total,
                payment_type=payment_type,
                split_type=split_type if payment_type == 'split' else None,
                card_type=card_type if payment_type in ['card', 'split'] else None,
                upi_type=upi_type if payment_type in ['upi', 'split'] else None,
                cash_amount=cash_amount,
                card_amount=card_amount,
                upi_amount=upi_amount,
                credit_due_amount=credit_due,
                status='completed',
                is_active=True,
                created_at=timezone.now()
            )

            for p, q, pr in order_items:
                SupplierOrderItem.objects.create(
                    order=order,
                    product=p,
                    quantity=q,
                    price=pr
                )

        return JsonResponse({
            'order_id': order.id,
            'total': round(total, 2),
            'status': order.status
        }, status=201)

    except ProductSupplier.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)



@login_required
def supplier_product_edit(request, product_id):
    product = get_object_or_404(ProductSupplier, id=product_id, is_available=True)
    users = Registration.objects.all()
    categories = CategorySupplier.objects.filter(is_available=True).order_by('name')
    payment_types = ['cash', 'card', 'upi', 'credit', 'split']  # For dropdown

    if request.method == "POST":
        # Get form data
        user_id = request.POST.get("created_by")
        category_id = request.POST.get("category_supplier")
        name = request.POST.get("name", "").strip()
        price = request.POST.get("price")
        stock = int(request.POST.get("stock") or 1)
        payment_type = request.POST.get("payment_type")
        card_type = request.POST.get("card_type")
        upi_type = request.POST.get("upi_type")
        split_type = request.POST.get("split_type")
        description = request.POST.get("description", "")
        hsn_code = request.POST.get("hsn_code", "")
        tax_rate = float(request.POST.get("tax_rate") or 0)
        image = request.FILES.get("image")

        # Validate required fields
        if not user_id or not category_id or not name or not price or not payment_type:
            messages.error(request, "Missing required fields")
            return redirect("supplier_product_edit", product_id=product.id)

        try:
            price = float(price)

            with transaction.atomic():
                # Update product
                product.created_by_id = user_id
                product.category_supplier_id = category_id
                product.name = name
                product.price = price
                product.stock = stock
                product.description = description
                product.hsn_code = hsn_code
                product.tax_rate = tax_rate
                if image:
                    product.image = image
                product.save()

                # Update last related order item if exists
                last_order_item = SupplierOrderItem.objects.filter(product=product).order_by('-id').first()
                if last_order_item:
                    order = last_order_item.order
                    order.total_amount = price * stock  # Simple total, no tax
                    order.payment_type = payment_type
                    order.split_type = split_type if payment_type == 'split' else None
                    order.card_type = card_type if payment_type in ['card', 'split'] else None
                    order.upi_type = upi_type if payment_type in ['upi', 'split'] else None

                    # Calculate payment amounts
                    cash_amount = card_amount = upi_amount = credit_due = None
                    if payment_type == 'cash':
                        cash_amount = order.total_amount
                    elif payment_type == 'card':
                        card_amount = order.total_amount
                    elif payment_type == 'upi':
                        upi_amount = order.total_amount
                    elif payment_type == 'credit':
                        credit_due = order.total_amount
                    elif payment_type == 'split':
                        if split_type == 'cash_card':
                            cash_amount = card_amount = order.total_amount / 2
                        elif split_type == 'cash_upi':
                            cash_amount = upi_amount = order.total_amount / 2
                        elif split_type == 'card_upi':
                            card_amount = upi_amount = order.total_amount / 2
                        elif split_type == 'cash_card_upi':
                            cash_amount = card_amount = upi_amount = order.total_amount / 3

                    # Save payment amounts
                    order.cash_amount = cash_amount
                    order.card_amount = card_amount
                    order.upi_amount = upi_amount
                    order.credit_due_amount = credit_due
                    order.save()

                    # Update last order item
                    last_order_item.quantity = stock
                    last_order_item.price = price
                    last_order_item.save()

            messages.success(request, "Product & Order updated successfully")
            return redirect("supplier_product_assign")

        except Exception as e:
            messages.error(request, f"Error updating product: {str(e)}")
            return redirect("supplier_product_edit", product_id=product.id)

    # GET request: render form with current values
    return render(request, "supplier_product_edit.html", {
        "product": product,
        "users": users,
        "categories": categories,
        "payment_types": payment_types,
    })

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.db import transaction

from .models import SupplierOrder, SupplierOrderItem, ProductSupplier


@login_required
def supplier_order_delete(request, pk):
    """
    Delete supplier order and restore product stock
    """

    order = get_object_or_404(SupplierOrder, pk=pk)

    try:
        with transaction.atomic():

            # ? Restore stock for each item in order
            order_items = SupplierOrderItem.objects.select_related(
                "product"
            ).filter(order=order)

            for item in order_items:
                product = item.product
                product.stock = (product.stock or 0) + item.quantity
                product.save(update_fields=["stock"])

            # ? Delete order (items auto deleted via CASCADE)
            order.delete()

        messages.warning(request, "Order deleted and stock restored!")

    except Exception as e:
        messages.error(request, f"Delete failed: {e}")

    return redirect("supplier_product_list")


from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Prefetch
from django.shortcuts import render
from datetime import timedelta
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Prefetch
from django.shortcuts import render

@login_required
def supplier_transactions(request):
    bok = Registration.objects.get(id=request.session['logg'])

    users = Registration.objects.exclude(
        User_role__in=[ 'staff', 'admin']
    )

    selected_user_id = request.GET.get("user")
    per_page = int(request.GET.get("per_page", 10))
    page_number = request.GET.get("page")
    search_q = request.GET.get("q", "").strip()
    date_filter = request.GET.get("date_filter")
    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")

    items_prefetch = Prefetch(
        "items",
        queryset=SupplierOrderItem.objects.select_related("product"),
    )

    orders = SupplierOrder.objects.select_related(
        "created_by"
    ).prefetch_related(
        items_prefetch
    ).order_by("-created_at")

    if selected_user_id and selected_user_id.isdigit():
        orders = orders.filter(created_by_id=selected_user_id)

    if search_q:
        orders = orders.filter(
            Q(items__product__name__icontains=search_q) |
            Q(created_by__First_name__icontains=search_q) |
            Q(payment_type__icontains=search_q)
        ).distinct()

    today = timezone.now().date()

    if date_filter == "today":
        orders = orders.filter(created_at__date=today)
    elif date_filter == "yesterday":
        orders = orders.filter(created_at__date=today - timedelta(days=1))
    elif date_filter == "week":
        orders = orders.filter(created_at__date__gte=today - timedelta(days=7))
    elif date_filter == "month":
        orders = orders.filter(created_at__year=today.year, created_at__month=today.month)
    elif date_filter == "year":
        orders = orders.filter(created_at__year=today.year)

    if from_date and to_date:
        orders = orders.filter(created_at__date__range=[from_date, to_date])

    paginator = Paginator(orders, per_page)
    products = paginator.get_page(page_number)

    return render(request, "supplier_transactions.html", {
        "users": users,
        "products": products,
        "selected_user_id": selected_user_id,
        "per_page": per_page,
        "per_page_options": [10, 25, 50, 100],
        "date_filter": date_filter,
        "bok": bok,
    })


from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.db.models import Sum, Count, F


from datetime import date
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Sum, Count, F
from django.shortcuts import render, get_object_or_404
from django.utils.timezone import now


from django.db.models import Sum, F, Value, DecimalField
from django.db.models.functions import Coalesce
from datetime import date
from django.utils.timezone import now
from datetime import date
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Value, DecimalField
from django.db.models.functions import Coalesce
from django.shortcuts import render, get_object_or_404
from django.utils.timezone import now


from datetime import date, timedelta
from django.db.models import Sum, DecimalField, Value
from django.db.models.functions import Coalesce
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils.timezone import now

@login_required
def supplier_reports(request):
    bok = get_object_or_404(Registration, id=request.session.get('logg'))

    users = Registration.objects.exclude(User_role__in=['staff','admin'])
    selected_user_id = request.GET.get("user")

    if selected_user_id:
        orders = SupplierOrder.objects.filter(
            created_by_id=selected_user_id,
            status='completed'
        )
    else:
        orders = SupplierOrder.objects.filter(status='completed')

    filter_type = request.GET.get('filter','today')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    today = date.today()

    if filter_type == 'today':
        orders = orders.filter(created_at__date=today)
    elif filter_type == 'yesterday':
        orders = orders.filter(created_at__date=today - timedelta(days=1))
    elif filter_type == 'week':
        start_week = today - timedelta(days=today.weekday())
        end_week = start_week + timedelta(days=6)
        orders = orders.filter(created_at__date__range=[start_week,end_week])
    elif filter_type == 'month':
        orders = orders.filter(created_at__year=today.year, created_at__month=today.month)
    elif filter_type == 'year':
        orders = orders.filter(created_at__year=today.year)
    elif filter_type == 'custom' and start_date and end_date:
        orders = orders.filter(created_at__date__range=[start_date,end_date])

    total_orders = orders.count()
    total_sales = orders.aggregate(
        total=Coalesce(Sum('total_amount'),Value(0),output_field=DecimalField())
    )['total']

    cash_total = orders.aggregate(
        total=Coalesce(Sum('cash_amount'),Value(0),output_field=DecimalField())
    )['total']

    credit_total = orders.aggregate(
        total=Coalesce(Sum('credit_due_amount'),Value(0),output_field=DecimalField())
    )['total']

    upi_breakdown = orders.values('upi_type').annotate(
        amount=Coalesce(Sum('upi_amount'),Value(0),output_field=DecimalField())
    )

    card_breakdown = orders.values('card_type').annotate(
        amount=Coalesce(Sum('card_amount'),Value(0),output_field=DecimalField())
    )

    return render(request,'supplier_reports.html',{
        'bok':bok,
        'users':users,
        'selected_user_id':selected_user_id or '',
        'total_orders':total_orders,
        'total_sales':total_sales,
        'cash_total':cash_total,
        'credit_total':credit_total,
        'upi_breakdown':upi_breakdown,
        'card_breakdown':card_breakdown,
        'filter_type':filter_type,
        'start_date':start_date,
        'end_date':end_date,
    })

from datetime import date, timedelta
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.db.models import Sum, DecimalField, Value
from django.db.models.functions import Coalesce
from django.utils.timezone import now

@login_required
def supplier_reports_canteen(request):
    bok = get_object_or_404(Registration, id=request.session.get('logg'))
    registration = get_object_or_404(Registration, user=request.user)

    # -----------------------------
    # FILTER INPUTS
    # -----------------------------
    filter_type = request.GET.get('filter', 'today')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    orders = SupplierOrder.objects.filter(
        created_by=registration,
        status='completed'
    )

    today = date.today()

    # -----------------------------
    # DATE FILTER LOGIC
    # -----------------------------
    if filter_type == 'today':
        orders = orders.filter(created_at__date=today)

    elif filter_type == 'yesterday':
        orders = orders.filter(created_at__date=today - timedelta(days=1))

    elif filter_type == 'week':
        start_week = today - timedelta(days=today.weekday())
        end_week = start_week + timedelta(days=6)
        orders = orders.filter(created_at__date__range=[start_week, end_week])

    elif filter_type == 'month':
        orders = orders.filter(
            created_at__year=today.year,
            created_at__month=today.month
        )

    elif filter_type == 'year':
        orders = orders.filter(created_at__year=today.year)

    elif filter_type == 'custom' and start_date and end_date:
        orders = orders.filter(created_at__date__range=[start_date, end_date])

    # -----------------------------
    # BASIC SUMMARY
    # -----------------------------
    total_orders = orders.count()

    total_sales = orders.aggregate(
        total=Coalesce(Sum('total_amount'), Value(0), output_field=DecimalField())
    )['total']

    # -----------------------------
    # PAYMENT TOTALS
    # -----------------------------
    cash_total = orders.aggregate(
        total=Coalesce(Sum('cash_amount'), Value(0), output_field=DecimalField())
    )['total']

    card_total = orders.aggregate(
        total=Coalesce(Sum('card_amount'), Value(0), output_field=DecimalField())
    )['total']

    upi_total = orders.aggregate(
        total=Coalesce(Sum('upi_amount'), Value(0), output_field=DecimalField())
    )['total']

    credit_total = orders.aggregate(
        total=Coalesce(Sum('credit_due_amount'), Value(0), output_field=DecimalField())
    )['total']

    # -----------------------------
    # BREAKDOWNS
    # -----------------------------
    upi_breakdown = orders.values('upi_type').annotate(
        amount=Coalesce(Sum('upi_amount'), Value(0), output_field=DecimalField())
    )

    card_breakdown = orders.values('card_type').annotate(
        amount=Coalesce(Sum('card_amount'), Value(0), output_field=DecimalField())
    )

    # -----------------------------
    # CHART DATA
    # -----------------------------
    chart_data = {
        'Cash': float(cash_total),
        'GPay': float(next((u['amount'] for u in upi_breakdown if u['upi_type'] == 'gpay'), 0)),
        'PhonePe': float(next((u['amount'] for u in upi_breakdown if u['upi_type'] == 'phonepe'), 0)),
        'Paytm': float(next((u['amount'] for u in upi_breakdown if u['upi_type'] == 'paytm'), 0)),
        'AXIS': float(next((c['amount'] for c in card_breakdown if c['card_type'] == 'axis'), 0)),
        'SBI': float(next((c['amount'] for c in card_breakdown if c['card_type'] == 'sbi'), 0)),
        'Credit': float(credit_total),
    }

    context = {
        'bok': bok,
        'total_orders': total_orders,
        'total_sales': total_sales,
        'cash_total': cash_total,
        'card_total': card_total,
        'upi_total': upi_total,
        'credit_total': credit_total,
        'upi_breakdown': upi_breakdown,
        'card_breakdown': card_breakdown,
        'chart_labels': list(chart_data.keys()),
        'chart_values': list(chart_data.values()),
        'filter_type': filter_type,
        'start_date': start_date,
        'end_date': end_date,
    }

    return render(request, 'supplier_reports_canteen.html', context)



from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
import json

from .models import Order, OrderItem, Product


# views.py
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.db import transaction
import json
# views.py
import json
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from django.db import transaction
from .models import Order, OrderItem
import json
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction

import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction
from django.utils import timezone


@login_required
def order_list_view(request):
    try:
        user = request.user
        bok = get_object_or_404(Registration, id=request.session.get("logg"))
    
        has_new_orders = Order.objects.filter(created_by=user, is_new=True).exists()
    
        gst_setting = GSTSetting.objects.filter(user=user).first()
        gst_enabled = gst_setting.is_enabled if gst_setting else False
        gst_percentage = gst_setting.gst_percentage if gst_enabled else 0
    
        search = request.GET.get("search", "").strip()
        date_filter = request.GET.get("filter", "daily")
        from_date = request.GET.get("from_date")
        to_date = request.GET.get("to_date")
    
        today = timezone.now().date()
    
        orders = (
            Order.objects.filter(created_by=user)
            .prefetch_related("items__product")
            .order_by("-created_at")
        )
    
        if search:
            orders = orders.filter(
                Q(id__icontains=search) |
                Q(token_no__icontains=search) |
                Q(staff__name__icontains=search) |
                Q(customer__name__icontains=search)
            )
    
        if date_filter == "daily":
            orders = orders.filter(created_at__date=today)
    
        elif date_filter == "weekly":
            start = today - timedelta(days=today.weekday())
            end = start + timedelta(days=6)
            orders = orders.filter(created_at__date__range=[start, end])
    
        elif date_filter == "monthly":
            orders = orders.filter(created_at__year=today.year, created_at__month=today.month)
    
        elif date_filter == "yearly":
            orders = orders.filter(created_at__year=today.year)
    
        if from_date:
            orders = orders.filter(created_at__date__gte=from_date)
        if to_date:
            orders = orders.filter(created_at__date__lte=to_date)
    
        return render(request, "order_lists.html", {
            "orders": orders,
            "bok": bok,
            "gst_enabled": gst_enabled,
            "gst_percentage": gst_percentage,
            "has_new_orders": has_new_orders,
        })
    except:
        return render(request,"maint.html")

@login_required
def order_details(request, pk):
    order = get_object_or_404(Order, id=pk)

    return JsonResponse({
        "id": order.id,
        "token_no": order.token_no or "N/A",
        "created_at": timezone.localtime(order.created_at).strftime("%d-%m-%Y %I:%M %p"),
        "customer": order.full_name or "Walk-in",

        "subtotal": float(order.subtotal),
        "discount": float(order.discount),
        "service_charge": float(order.service_charge),
        "cgst_amount": float(order.cgst_amount),
        "sgst_amount": float(order.sgst_amount),
        "round_off": float(order.round_off),
        "grand_total": float(order.grand_total),
        "is_new": order.is_new,

        "items": [
            {
                "product_name": i.product.name if i.product else "Item",
                "quantity": i.quantity,
                "price": float(i.price),
            }
            for i in order.items.all()
        ],

        "cash_payments": list(order.cash_payments.values("amount")),
        "upi_payments": list(order.upi_payments.values("upi_app", "amount")),
        "card_payments": list(order.card_payments.values("card_type", "amount")),
        "credit_payments": list(order.credit_payments.values("is_partial", "amount")),
    })



@login_required
@require_POST
def cancel_order(request):
    try:
        payload = json.loads(request.body)
        order_id = payload.get("order_id")

        order = get_object_or_404(Order, id=order_id, is_active=True)

        with transaction.atomic():

            for item in order.items.all():
                if item.product:
                    item.product.stock += item.quantity
                    item.product.save(update_fields=["stock"])

            CashPayment.objects.filter(order=order).delete()
            UPIPayment.objects.filter(order=order).delete()
            CardPayment.objects.filter(order=order).delete()
            CreditPayment.objects.filter(order=order).delete()

            order.is_active = False
            order.is_new = False
            order.cancelled_at = timezone.now()
            order.save()

        return JsonResponse({"success": True, "message": "Order cancelled"})

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta
from .models import Order, Registration  # Adjust the import according to your app

@login_required
def cancelled_orders_view(request):
    user = request.user
    bok = get_object_or_404(Registration, id=request.session.get("logg"))

    # Get search and filter parameters
    search = request.GET.get("search", "").strip()
    date_filter = request.GET.get("filter", "daily")
    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")

    today = timezone.now().date()

    # Cancelled orders queryset
    orders = (
        Order.objects.filter(created_by=user, is_active=False)
        .prefetch_related("items__product")
        .order_by("-created_at")  # Order by creation date instead of cancelled_at
    )

    # Apply search filter
    if search:
        orders = orders.filter(
            Q(id__icontains=search) |
            Q(token_no__icontains=search) |
            Q(staff__name__icontains=search) |
            Q(customer__name__icontains=search)
        )

    # Apply date filters
    if date_filter == "daily":
        orders = orders.filter(created_at__date=today)
    elif date_filter == "weekly":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        orders = orders.filter(created_at__date__range=[start, end])
    elif date_filter == "monthly":
        orders = orders.filter(created_at__year=today.year, created_at__month=today.month)
    elif date_filter == "yearly":
        orders = orders.filter(created_at__year=today.year)

    # Apply custom from_date and to_date filters
    if from_date:
        orders = orders.filter(created_at__date__gte=from_date)
    if to_date:
        orders = orders.filter(created_at__date__lte=to_date)

    return render(request, "cancelled_orders.html", {
        "orders": orders,
        "bok": bok,
    })

        
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.db import transaction
import json

@login_required
def cancel_order(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid method"})

    try:
        payload = json.loads(request.body)
        order_id = payload.get("order_id")

        # 1. Fetch the order (we don't need is_active=True anymore as we delete the record)
        order = get_object_or_404(Order, id=order_id, created_by=request.user)

        with transaction.atomic():
            # 2. Prepare the snapshot for the CancelledOrder model
            items_list = []
            for item in order.items.all():
                items_list.append({
                    "product_name": item.product.name if item.product else "Deleted Product",
                    "quantity": item.quantity,
                    "price": str(item.price),
                    "subtotal": str(item.subtotal)
                })

                # 3. Restore Stock in Product Model
                if item.product:
                    item.product.stock += item.quantity
                    item.product.save(update_fields=["stock"])

            # 4. Handle Credit Reversal (Update CreditAccount used_credit)
            for cp in order.credit_payments.all():
                if cp.credit_account:
                    # Subtract the credit amount used from the account
                    cp.credit_account.used_credit = max(Decimal("0.00"), cp.credit_account.used_credit - cp.amount)
                    cp.credit_account.save(update_fields=["used_credit"])

            # 5. Archive into the new model
            CancelledOrder.objects.create(
                original_order_id=order.id,
                token_no=order.token_no,
                customer_name=order.customer.name if order.customer else "Walk-in",
                total_amount=order.grand_total,
                payment_method=order.payment_method,
                items_snapshot=items_list,
                cancelled_by=request.user
            )

            # 6. Delete original order
            # Note: Because of on_delete=models.CASCADE in your models, 
            # this automatically deletes OrderItems, CashPayment, UPIPayment, etc.
            order.delete()

        return JsonResponse({"success": True, "message": ""})

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})

@login_required
def cancelled_orders_view(request):
    user = request.user
    # Fetch your session-based registration object
    bok = get_object_or_404(Registration, id=request.session.get("logg"))

    search = request.GET.get("search", "").strip()
    date_filter = request.GET.get("filter", "daily")
    today = timezone.now().date()

    # Query the Archive model
    orders = CancelledOrder.objects.filter(cancelled_by=user)

    if search:
        orders = orders.filter(
            Q(original_order_id__icontains=search) | 
            Q(customer_name__icontains=search) |
            Q(token_no__icontains=search)
        )

    if date_filter == "daily":
        orders = orders.filter(cancelled_at__date=today)
    elif date_filter == "weekly":
        orders = orders.filter(cancelled_at__date__gte=today - timedelta(days=7))

    return render(request, "cancelled_orders.html", {
        "orders": orders.order_by("-cancelled_at"),
        "bok": bok,
    })




from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from .models import Order, CancelledOrder, Registration
from django.db.models import Q
import json

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.timezone import make_aware
from datetime import datetime, time
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.timezone import make_aware
from datetime import datetime, time

from .models import Order, Registration, CancelledOrder

from datetime import datetime, time
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils.timezone import make_aware



from datetime import datetime, time
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.utils.timezone import make_aware
from django.db.models import Prefetch
from datetime import datetime, time
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.utils.timezone import make_aware
from django.db.models import Q, Prefetch
from datetime import datetime, time
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Prefetch
from django.shortcuts import render, get_object_or_404
from django.utils.timezone import make_aware
from datetime import datetime, time
from django.db.models import Q, Prefetch
from django.utils.timezone import make_aware
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404

from datetime import datetime, timedelta, time
from django.utils.timezone import make_aware, now
from django.db.models import Q, Prefetch
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required

from datetime import datetime, timedelta, time
from django.utils.timezone import make_aware, now
from django.db.models import Q, Prefetch
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required


from datetime import datetime, timedelta, time
from django.utils.timezone import make_aware, now
from django.db.models import Q, Prefetch
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator

from datetime import datetime, timedelta, time
from decimal import Decimal
from django.utils.timezone import make_aware, now
from django.db.models import Q, Prefetch, Max
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from .models import Registration, Order, CancelledOrder, OrderItem, Customer, CashPayment, CreditPayment, CardPayment, UPIPayment

@login_required
def order_management(request):
    bok = get_object_or_404(Registration, id=request.session.get("logg"))
    branches = Registration.objects.select_related("user")

    all_orders = Order.objects.none()
    cancelled_orders = CancelledOrder.objects.none()

    branch_id = request.GET.get("branch")
    date_filter = request.GET.get("date_filter", "today")
    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")
    search = request.GET.get("search", "").strip()
    page_number_active = request.GET.get("page_active", 1)
    page_number_cancelled = request.GET.get("page_cancelled", 1)

    today = now().date()
    start_datetime = end_datetime = None

    # ---------- DATE FILTER ----------
    if date_filter == "today":
        start_datetime = make_aware(datetime.combine(today, time.min))
        end_datetime = make_aware(datetime.combine(today, time.max))
    elif date_filter == "yesterday":
        yday = today - timedelta(days=1)
        start_datetime = make_aware(datetime.combine(yday, time.min))
        end_datetime = make_aware(datetime.combine(yday, time.max))
    elif date_filter == "weekly":
        start_datetime = make_aware(datetime.combine(today - timedelta(days=6), time.min))
        end_datetime = make_aware(datetime.combine(today, time.max))
    elif date_filter == "monthly":
        start_datetime = make_aware(datetime.combine(today.replace(day=1), time.min))
        end_datetime = make_aware(datetime.combine(today, time.max))
    elif date_filter == "yearly":
        start_datetime = make_aware(datetime.combine(today.replace(month=1, day=1), time.min))
        end_datetime = make_aware(datetime.combine(today, time.max))
    elif date_filter == "custom" and from_date and to_date:
        start_datetime = make_aware(datetime.combine(datetime.strptime(from_date, "%Y-%m-%d"), time.min))
        end_datetime = make_aware(datetime.combine(datetime.strptime(to_date, "%Y-%m-%d"), time.max))

    # ---------- QUERY ORDERS ----------
    if branch_id and start_datetime and end_datetime:
        branch = get_object_or_404(Registration, id=branch_id)

        # ALL ORDERS
        all_orders_qs = Order.objects.filter(
            created_at__range=(start_datetime, end_datetime)
        ).filter(
            Q(created_by=branch.user) | Q(staff__registration=branch)
        ).select_related("customer", "staff", "created_by").prefetch_related(
            Prefetch("items", queryset=OrderItem.objects.select_related("product"))
        ).order_by("-created_at")

        # CANCELLED ORDERS
        cancelled_orders_qs = CancelledOrder.objects.filter(
            cancelled_at__range=(start_datetime, end_datetime),
            cancelled_by=branch.user
        ).order_by("-cancelled_at")

        # SEARCH FILTER
        if search:
            all_orders_qs = all_orders_qs.filter(
                Q(token_no__icontains=search) |
                Q(customer__name__icontains=search) |
                Q(staff__name__icontains=search)
            )
            cancelled_orders_qs = cancelled_orders_qs.filter(
                Q(token_no__icontains=search) |
                Q(customer_name__icontains=search)
            )

        # PAGINATION
        paginator_active = Paginator(all_orders_qs, 10)
        all_orders = paginator_active.get_page(page_number_active)

        paginator_cancelled = Paginator(cancelled_orders_qs, 10)
        cancelled_orders = paginator_cancelled.get_page(page_number_cancelled)

    return render(request, "order_management.html", {
        "branches": branches,
        "all_orders": all_orders,
        "cancelled_orders": cancelled_orders,
        "selected_branch": branch_id,
        "date_filter": date_filter,
        "from_date": from_date,
        "to_date": to_date,
        "search": search,
        "bok":bok,
    })

# ---------- DELETE ORDER ----------
@login_required
def delete_order(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    # Save in CancelledOrder
    CancelledOrder.objects.create(
        original_order_id=order.id,
        token_no=order.token_no,
        customer_name=order.customer.name if order.customer else "Walk-in",
        total_amount=order.grand_total,
        payment_method=order.payment_method,
        items_snapshot=[{
            "product": item.product.name if item.product else "",
            "quantity": item.quantity,
            "price": str(item.price)
        } for item in order.items.all()],
        cancelled_by=request.user
    )
    order.is_active = False
    order.save(update_fields=["is_active"])
    messages.success(request, f"Order #{order.id} cancelled successfully")
    return redirect(request.META.get("HTTP_REFERER", "/order-management/"))

from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render, redirect
from django.db import transaction
from decimal import Decimal
import json
from .models import Order, OrderItem, Customer, CashPayment, CardPayment, UPIPayment, CreditPayment, GSTSetting, PendingPayment, Product, CreditAccount

from decimal import Decimal
import json

from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required

from .models import (
    Order, OrderItem, Product, Customer, GSTSetting,
    CashPayment, CardPayment, UPIPayment, CreditPayment,
    CreditAccount, PendingPayment
)

@login_required
@csrf_exempt
def edit_order(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    if request.method == "POST":
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"success": False, "error": "Invalid JSON"})

        try:
            with transaction.atomic():

                # ---------- CUSTOMER ----------
                customer_data = data.get("customer", {})
                if customer_data:
                    customer, _ = Customer.objects.update_or_create(
                        id=order.customer.id if order.customer else None,
                        defaults={
                            "name": customer_data.get("name", "Walk-in"),
                            "contact": customer_data.get("contact", ""),
                            "address": customer_data.get("address", "")
                        }
                    )
                    order.customer = customer

                # ---------- ORDER FIELDS ----------
                for field in [
                    "discount", "service_charge", "round_off",
                    "gst_enabled", "remarks", "status"
                ]:
                    if field in data:
                        setattr(order, field, data[field])

                order.save()

                # ---------- ITEMS ----------
                OrderItem.objects.filter(order=order).delete()

                for i in data.get("cart", []):
                    product = Product.objects.filter(id=i["id"]).first()
                    if product and int(i["qty"]) > 0:
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            quantity=int(i["qty"]),
                            price=Decimal(i["price"])
                        )

                # ---------- GST ----------
                subtotal = order.subtotal
                gst_percentage = Decimal("0")
                gst_setting = GSTSetting.objects.first()
                if order.gst_enabled and gst_setting:
                    gst_percentage = Decimal(gst_setting.gst_percentage)

                gst_amount = (subtotal * gst_percentage / 100).quantize(Decimal("0.01"))
                order.sgst_amount = gst_amount / 2
                order.cgst_amount = gst_amount / 2
                order.save()

                # ---------- PAYMENTS ----------
                for model in [CashPayment, CardPayment, UPIPayment, CreditPayment]:
                    model.objects.filter(order=order).delete()

                total_paid = Decimal("0")

                for p in data.get("payments", []):
                    amount = Decimal(p.get("amount", 0))
                    if amount <= 0:
                        continue

                    total_paid += amount
                    method = p.get("method")

                    if method == "CASH":
                        CashPayment.objects.create(order=order, amount=amount)

                    elif method == "CARD":
                        CardPayment.objects.create(
                            order=order,
                            amount=amount,
                            card_type=p.get("card_type", "CARD")
                        )

                    elif method == "UPI":
                        UPIPayment.objects.create(
                            order=order,
                            amount=amount,
                            upi_app=p.get("upi_app", "GPAY")
                        )

                    elif method == "CREDIT":
                        CreditPayment.objects.create(order=order, amount=amount)

                # ---------- PENDING ----------
                order.pending_amount = max(order.grand_total - total_paid, 0)
                order.payment_method = "SPLIT" if order.pending_amount > 0 else "FULL"
                order.save()

                return JsonResponse({"success": True})

        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})

    # ---------- GET ----------
    order_data = {
        "customer": {
            "name": order.customer.name if order.customer else "",
            "contact": order.customer.contact if order.customer else "",
            "address": order.customer.address if order.customer else "",
        },
        "cart": [
            {
                "id": i.product.id,
                "name": i.product.name,
                "qty": i.quantity,
                "price": float(i.price)
            } for i in order.items.all()
        ],
        "payments": [],
        "discount": float(order.discount),
        "service_charge": float(order.service_charge),
        "round_off": float(order.round_off),
        "gst_enabled": order.gst_enabled,
        "gst_percentage": float(GSTSetting.objects.first().gst_percentage)
    }

    return render(request, "edit_order.html", {
        "order": order,
        "order_data": json.dumps(order_data)
    })

from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.db import transaction
import json
from decimal import Decimal
from .models import CancelledOrder, User  # adjust import as needed
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponseRedirect
from django.urls import reverse
from django.db import transaction
from decimal import Decimal
from .models import CancelledOrder
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponseRedirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from decimal import Decimal, InvalidOperation
import json

from .models import CancelledOrder, Customer

def safe_decimal(value, default=Decimal("0.00")):
    """
    Convert input to Decimal safely. Returns default if conversion fails.
    """
    try:
        if value in [None, ""]:
            return default
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return default
import json
from decimal import Decimal
from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction

from decimal import Decimal
import json

from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction

from .models import CancelledOrder, Customer


# -----------------------------
# Helper: Safe Decimal Conversion
# -----------------------------
def safe_decimal(val):
    """Safely convert to Decimal, default to 0.00."""
    try:
        return Decimal(val)
    except (TypeError, ValueError, Decimal.InvalidOperation):
        return Decimal("0.00")


# -----------------------------
# Edit Cancelled Order
# -----------------------------
@login_required
@csrf_exempt
def edit_cancelled_order(request, cancelled_order_id):
    """
    Edit an existing CancelledOrder.
    Supports GET (render page) and POST (update fields)
    """
    cancelled_order = get_object_or_404(CancelledOrder, id=cancelled_order_id)

    # ----------------- GET -----------------
    if request.method == "GET":
        try:
            order_data = {
                "id": cancelled_order.id,
                "token_no": cancelled_order.token_no,
                "customer": {
                    "id": cancelled_order.customer.id if cancelled_order.customer else None,
                    "name": cancelled_order.customer.name if cancelled_order.customer else cancelled_order.customer_name,
                    "contact": getattr(cancelled_order.customer, "contact", ""),
                    "address": getattr(cancelled_order.customer, "address", ""),
                },
                "items_snapshot": cancelled_order.items_snapshot or [],
                "payments": getattr(cancelled_order, "payments_snapshot", []),
                "total_amount": float(cancelled_order.total_amount),
                "payment_method": cancelled_order.payment_method,
                "notes": getattr(cancelled_order, "notes", ""),
                "gst_enabled": getattr(cancelled_order, "gst_enabled", False),
                "gst_percentage": getattr(cancelled_order, "gst_percentage", 0),
            }
        except Exception:
            order_data = {}

        return render(request, "edit_cancelled_order.html", {
            "cancelled_order": cancelled_order,
            "order_data": order_data,            # Prefill in template
            "order_data_json": json.dumps(order_data)  # For JS
        })

    # ----------------- POST -----------------
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"success": False, "error": "Invalid JSON"})

    try:
        with transaction.atomic():
            # -------- CUSTOMER --------
            customer_data = data.get("customer", {})
            customer = None
            if customer_data:
                if customer_data.get("id"):
                    customer = Customer.objects.filter(id=customer_data["id"]).first()
                else:
                    customer, _ = Customer.objects.get_or_create(
                        name=customer_data.get("name", "Walk-in"),
                        defaults={
                            "contact": customer_data.get("contact", ""),
                            "address": customer_data.get("address", "")
                        }
                    )
                cancelled_order.customer = customer
                cancelled_order.customer_name = customer.name if customer else customer_data.get("name", "Walk-in")

            # -------- BASIC FIELDS --------
            cancelled_order.token_no = data.get("token_no", cancelled_order.token_no)
            cancelled_order.payment_method = data.get("payment_method", cancelled_order.payment_method)
            cancelled_order.total_amount = safe_decimal(data.get("total_amount", cancelled_order.total_amount))
            cancelled_order.notes = data.get("notes", getattr(cancelled_order, "notes", ""))
            cancelled_order.gst_enabled = data.get("gst_enabled", getattr(cancelled_order, "gst_enabled", False))
            cancelled_order.gst_percentage = data.get("gst_percentage", getattr(cancelled_order, "gst_percentage", 0))

            # -------- ITEMS SNAPSHOT --------
            items_snapshot = data.get("items_snapshot")
            if items_snapshot is not None:
                cancelled_order.items_snapshot = items_snapshot  # JSONField

            # -------- PAYMENTS --------
            payments = data.get("payments")
            if payments is not None:
                cancelled_order.payments_snapshot = payments  # JSONField

            cancelled_order.save()

            return JsonResponse({
                "success": True,
                "message": "Cancelled order updated successfully",
                "redirect_url": reverse("edit_cancelled_order", args=[cancelled_order.id])
            })

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from .models import Order, CancelledOrder
import json

@login_required
@csrf_exempt
def bulk_delete_orders(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request method"})

    try:
        data = json.loads(request.body)
        order_type = data.get("type")
        ids = data.get("ids", [])
        if not ids:
            return JsonResponse({"success": False, "error": "No IDs provided"})

        if order_type == "active":
            Order.objects.filter(id__in=ids).delete()
        elif order_type == "cancelled":
            CancelledOrder.objects.filter(id__in=ids).delete()
        else:
            return JsonResponse({"success": False, "error": "Invalid order type"})

        return JsonResponse({"success": True})
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})



from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from .models import CancelledOrder

@login_required
@csrf_exempt
def delete_cancelled_order(request, cancelled_order_id):
    """
    Delete a CancelledOrder.
    """
    cancelled_order = get_object_or_404(CancelledOrder, id=cancelled_order_id)

    if request.method == "POST":
        try:
            cancelled_order.delete()
            messages.success(request, f"Cancelled order #{cancelled_order_id} deleted successfully.")
        except Exception as e:
            messages.error(request, f"Error deleting cancelled order: {str(e)}")

        # Redirect to list page (adjust URL as needed)
        return redirect('order_management')

    # Optional: confirm deletion page
    return render(request, "confirm_delete.html", {"cancelled_order": cancelled_order})

@login_required
@csrf_exempt
def delete_order(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if request.method == "POST":
        try:
            with transaction.atomic():
                # Optional: archive order to CancelledOrder before deletion
                # CancelledOrder.objects.create(
                #     original_order_id=order.id,
                #     token_no=order.token_no,
                #     customer_name=order.customer.name if order.customer else "Walk-in",
                #     total_amount=order.grand_total,
                #     payment_method=order.payment_method,
                #     items_snapshot=[{"product": i.product.name, "qty": i.quantity, "price": float(i.price)} for i in order.items.all()],
                #     cancelled_by=request.user
                # )
                order.delete()
                return redirect("order_management")
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return redirect("order_management")


from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from decimal import Decimal
import json

from .models import (
    Order, OrderItem, Product, Category, Customer,
    CashPayment, CardPayment, UPIPayment, CreditPayment,
    GSTSetting, Registration
)


from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from decimal import Decimal, InvalidOperation
from django.db import transaction
import json

from .models import (
    Order, OrderItem, Customer, Product, Category, GSTSetting,
    CashPayment, CardPayment, UPIPayment, CreditPayment, Registration
)

def safe_decimal(value, default=Decimal("0.00")):
    """
    Convert input to Decimal safely. Returns default if conversion fails.
    """
    try:
        if value in [None, ""]:
            return default
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return default
from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.urls import reverse
from django.db import transaction
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
import json

from .models import Order, OrderItem, Product, Customer, Category, GSTSetting, CashPayment, CardPayment, UPIPayment, CreditPayment, Registration

def safe_decimal(value):
    try:
        return Decimal(str(value))
    except:
        return Decimal("0.00")

@login_required
@csrf_exempt
def edit_order(request, order_id):
    user = request.user

    # =========================
    # GET ? Load order in POS
    # =========================
    if request.method == "GET":
        bok = get_object_or_404(Registration, id=request.session.get("logg"))
        order = get_object_or_404(Order, id=order_id)

        categories = Category.objects.filter(created_by=user)
        products = Product.objects.filter(created_by=user)
        gst_setting = GSTSetting.objects.first()
        credit_accounts = Customer.objects.all()
        has_new_orders = Order.objects.filter(created_by=user, is_new=True).exists()

        # -------- CART --------
        cart = []
        for item in order.items.all():
            cart.append({
                "id": item.product.id,
                "name": item.product.name,
                "price": float(item.price),
                "qty": item.quantity,
                "subtotal": float(item.subtotal),
                "stock": item.product.stock,
                "hsn": getattr(item.product, "hsn_code", ""),
                "tax_rate": float(getattr(item.product, "tax_rate", 0)),
            })

        # -------- PAYMENTS --------
        payments = []
        for p in order.cash_payments.all():
            payments.append({"method": "CASH", "amount": float(p.amount)})
        for p in order.card_payments.all():
            payments.append({"method": "CARD", "amount": float(p.amount), "card_type": p.card_type})
        for p in order.upi_payments.all():
            payments.append({"method": "UPI", "amount": float(p.amount), "upi_app": p.upi_app})
        for p in order.credit_payments.all():
            payments.append({
                "method": "CREDIT",
                "amount": float(p.amount),
                "credit_account_id": p.credit_account.id if p.credit_account else None,
                "credit_name": p.credit_account.name if p.credit_account else ""
            })

        # -------- ORDER DATA --------
        order_data = {
            "id": order.id,
            "token_no": order.token_no,
            "customer": {
                "id": order.customer.id if order.customer else None,
                "name": order.customer.name if order.customer else "Walk-in",
                "contact": order.customer.contact if order.customer else "",
                "address": order.customer.address if order.customer else "",
            
            },
            "cart": cart,
            "subtotal": float(order.subtotal),
            "discount": float(order.discount),
            "service_charge": float(order.service_charge),
            "round_off": float(order.round_off),
            "gst_enabled": order.gst_enabled,
            "gst_percentage": float(gst_setting.gst_percentage) if gst_setting else 0,
            "sgst": float(order.sgst_amount),
            "cgst": float(order.cgst_amount),
            "total": float(order.grand_total),
            "pending_amount": float(order.pending_amount),
            "payment_method": order.payment_method,
            "payments": payments,
        }

        return render(request, "pos_edit.html", {
            "order": order,
            "categories": categories,
            "products": products,
            "credit_accounts": credit_accounts,
            "gst_setting": gst_setting,
            "bok": bok,
            "has_new_orders": has_new_orders,
            "order_data": json.dumps(order_data)
        })

    # =========================
    # POST ? Save edited order
    # =========================
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"success": False, "error": "Invalid JSON"})

    try:
        with transaction.atomic():
            order = get_object_or_404(Order, id=order_id)

            # -------- CUSTOMER --------
            customer_data = data.get("customer", {})
            if customer_data:
                customer, _ = Customer.objects.get_or_create(
                    name=customer_data.get("name", "Walk-in"),
                    defaults={
                        "contact": customer_data.get("contact", ""),
                        "address": customer_data.get("address", "")
                    }
                )
                order.customer = customer

            # -------- ORDER FIELDS --------
            order.discount = safe_decimal(data.get("discount"))
            order.service_charge = safe_decimal(data.get("service_charge"))
            order.round_off = safe_decimal(data.get("round_off"))
            order.gst_enabled = bool(data.get("gst_enabled", False))
            order.token_no = data.get("token_no", order.token_no)
            order.save()

            # -------- ITEMS --------
            OrderItem.objects.filter(order=order).delete()
            for item in data.get("cart", []):
                product = Product.objects.filter(id=item.get("id")).first()
                qty = int(item.get("qty", 0))
                price = safe_decimal(item.get("price"))
                if product and qty > 0:
                    OrderItem.objects.create(order=order, product=product, quantity=qty, price=price)

            # -------- GST --------
            gst_setting = GSTSetting.objects.first()
            gst_percent = safe_decimal(gst_setting.gst_percentage) if order.gst_enabled and gst_setting else Decimal("0")
            gst_amount = (order.subtotal * gst_percent / 100).quantize(Decimal("0.01"))
            order.sgst_amount = (gst_amount / 2).quantize(Decimal("0.01"))
            order.cgst_amount = (gst_amount / 2).quantize(Decimal("0.01"))
            order.save()

            # -------- PAYMENTS --------
            CashPayment.objects.filter(order=order).delete()
            CardPayment.objects.filter(order=order).delete()
            UPIPayment.objects.filter(order=order).delete()
            CreditPayment.objects.filter(order=order).delete()

            total_paid = Decimal("0.00")
            for p in data.get("payments", []):
                amount = safe_decimal(p.get("amount"))
                if amount <= 0:
                    continue
                total_paid += amount
                method = p.get("method")
                if method == "CASH":
                    CashPayment.objects.create(order=order, amount=amount)
                elif method == "CARD":
                    CardPayment.objects.create(order=order, amount=amount, card_type=p.get("card_type"))
                elif method == "UPI":
                    UPIPayment.objects.create(order=order, amount=amount, upi_app=p.get("upi_app"))
                elif method == "CREDIT":
                    credit = Customer.objects.filter(id=p.get("credit_account_id")).first()
                    CreditPayment.objects.create(order=order, amount=amount, credit_account=credit)

            # -------- BALANCE --------
            order.pending_amount = max(order.grand_total - total_paid, Decimal("0.00"))
            order.payment_method = "SPLIT" if order.pending_amount > 0 else "FULL"
            order.save()

            return JsonResponse({
                "success": True,
                "message": "Order updated successfully",
                "redirect_url": reverse("order_management")
            })

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})











from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction
from django.core.exceptions import ValidationError

from .models import Product, Wastage, WastageItem


# ================================
# ADD PAGE
# ================================
@login_required
def wastage_add_page(request):
    bok = Registration.objects.get(id=request.session['logg'])
    products = Product.objects.filter(created_by=request.user)
    categories = Category.objects.filter(is_available=True)  # only available categories
    return render(request, "add_wastage.html", {"products": products, "categories": categories,"bok":bok,})


# ================================
# LIST PAGE
# ================================
@login_required
def wastage_list_page(request):
    bok = Registration.objects.get(id=request.session['logg'])
    return render(request, "wastage_list.html",{"bok":bok,})


# ================================
# LIST API
# ================================
@login_required
def wastage_list_api(request):
    wastages = Wastage.objects.filter(created_by=request.user).prefetch_related("items__product").order_by("-id")

    data = []
    for w in wastages:
        for item in w.items.all():
            data.append({
                "id": w.id,
                "product": item.product.name,
                "quantity": item.quantity,
          
                "date": w.manual_date.strftime("%Y-%m-%d"),
            })

    return JsonResponse(data, safe=False)

from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction
from django.core.exceptions import ValidationError

@login_required
@require_POST
def wastage_create(request):
    bok = Registration.objects.get(id=request.session['logg'])
    try:
        products = request.POST.getlist("product_id[]")
        quantities = request.POST.getlist("quantity[]")


        if not products:
            # Optionally, you can add a message here using Django messages framework
            return redirect('wastage_list')  # Redirect even if no products selected

        with transaction.atomic():
            wastage = Wastage.objects.create(created_by=request.user)

            for i, product_id in enumerate(products):
                product = get_object_or_404(Product, id=product_id, created_by=request.user)
                quantity = int(quantities[i])


                WastageItem.objects.create(
                    wastage=wastage,
                    product=product,
                    quantity=quantity,

                )

        # Redirect to wastage list page after successful creation
        return redirect('wastage_list_page',{"bok":bok,})

    except ValidationError as e:
        # You can also use messages to show errors
        return redirect('wastage_list_page')

    except Exception as e:
        # Log the exception if needed
        return redirect('wastage_list_page')


# ================================
# EDIT PAGE
# ================================
@login_required
def wastage_edit_page(request, id):
    bok = Registration.objects.get(id=request.session['logg'])
    """
    Render the wastage edit page with products and categories.
    """
    wastage = get_object_or_404(Wastage, id=id, created_by=request.user)
    
    # Fetch products for the current user
    products = Product.objects.filter(created_by=request.user)
    
    # Fetch categories (only available ones)
    categories = Category.objects.filter(created_by=request.user, is_available=True).order_by('name')
    
    return render(request, "edit_wastage.html", {
        "wastage": wastage,
        "products": products,
        "categories": categories,  # Pass categories to template
        "bok":bok,
    })
# ================================
# UPDATE WASTAGE ITEMS
# ================================
from django.contrib import messages

@login_required
@require_POST
def wastage_update(request, id):
    bok = Registration.objects.get(id=request.session['logg'])
    wastage = get_object_or_404(Wastage, id=id, created_by=request.user)

    try:
        product_ids = request.POST.getlist("product_id[]")
        quantities = request.POST.getlist("quantity[]")

        with transaction.atomic():
            # Delete old items (restores stock)
            wastage.items.all().delete()

            # Add updated items
            for i, product_id in enumerate(product_ids):
                product = get_object_or_404(Product, id=product_id, created_by=request.user)
                quantity = int(quantities[i])

                WastageItem.objects.create(
                    wastage=wastage,
                    product=product,
                    quantity=quantity,
                )

        messages.success(request, "Wastage updated successfully!")
        return redirect("wastage_list_page", {"bok":bok})

    except ValidationError as e:
        messages.error(request, f"Validation error: {str(e)}")
        return redirect("wastage_edit_page", id=wastage.id)

    except Exception as e:
        messages.error(request, "Something went wrong. Please try again.")
        return redirect("wastage_edit_page", id=wastage.id)


# ================================
# DELETE WASTAGE
# ================================
@login_required
@require_POST
def wastage_delete(request, id):
    wastage = get_object_or_404(Wastage, id=id, created_by=request.user)

    with transaction.atomic():
        # Delete items first to restore stock
        wastage.items.all().delete()
        wastage.delete()

    return JsonResponse({"success": True})


from collections import defaultdict
from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta, datetime
from .models import Wastage

from collections import defaultdict
from datetime import datetime, timedelta
from django.shortcuts import render
from django.utils import timezone
from .models import Wastage, WastageItem, Product

def wastage_reports(request):
    # ---------------------- DATE FILTER ----------------------
    selected_filter = request.GET.get('filter', 'today')
    start_date_str = request.GET.get('start')
    end_date_str = request.GET.get('end')
    today = timezone.localdate()

    start = end = today  # default values

    if selected_filter == 'today':
        start = end = today
    elif selected_filter == 'yesterday':
        start = end = today - timedelta(days=1)
    elif selected_filter == 'week':
        start = today - timedelta(days=today.weekday())  # Monday
        end = start + timedelta(days=6)  # Sunday
    elif selected_filter == 'month':
        start = today.replace(day=1)
        # last day of the month
        if today.month == 12:
            end = today.replace(day=31)
        else:
            next_month_start = today.replace(month=today.month+1, day=1)
            end = next_month_start - timedelta(days=1)
    elif selected_filter == 'year':
        start = today.replace(month=1, day=1)
        end = today.replace(month=12, day=31)
    elif selected_filter == 'custom' and start_date_str and end_date_str:
        try:
            start = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            start = end = today

    # ---------------------- FILTER WASTAGE ----------------------
    wastage_entries = Wastage.objects.filter(
        created_by=request.user,
        manual_date__gte=start,
        manual_date__lte=end
    ).prefetch_related('items', 'items__product')

    total_wastage_records = wastage_entries.count()

    # ---------------------- AGGREGATE WASTAGE ----------------------
    total_items_wasted = sum(
        item.quantity for wastage in wastage_entries for item in wastage.items.all()
    )

    wastage_by_product = defaultdict(int)
    for wastage in wastage_entries:
        for item in wastage.items.all():
            wastage_by_product[item.product.name] += item.quantity

    # ---------------------- DAILY WASTAGE TREND ----------------------
    daily_wastage_trend = defaultdict(int)
    for wastage in wastage_entries.order_by("manual_date"):
        for item in wastage.items.all():
            daily_wastage_trend[wastage.manual_date] += item.quantity

    # convert trend to JSON-like list for Chart.js
    daily_wastage_json = [
        {"date": date.strftime("%Y-%m-%d"), "quantity": qty}
        for date, qty in sorted(daily_wastage_trend.items())
    ]

    # ---------------------- CONTEXT ----------------------
    context = {
        "selected_filter": selected_filter,
        "start_date": start,
        "end_date": end,
        "total_wastage_records": total_wastage_records,
        "total_items_wasted": total_items_wasted,
        "wastage_by_product": dict(wastage_by_product),
        "daily_wastage_json": daily_wastage_json,
        "wastage_entries": wastage_entries,
    }

    return render(request, "wastage_reports.html", context)



from decimal import Decimal
from django.db import transaction
from django.contrib import messages

@login_required
@transaction.atomic
def customer_repay(request):
    if request.method == "POST":

        customer_id = request.POST.get("customer_id")
        amount = request.POST.get("amount")
        method = request.POST.get("repayment_method")
        upi_app = request.POST.get("upi_app")
        card_type = request.POST.get("card_type")

        if not customer_id or not amount:
            messages.error(request, "Invalid request")
            return redirect("credit_list")

        amount = Decimal(amount)

        # Get all unpaid credits for this customer
        credits = CreditPayment.objects.filter(
            order__customer_id=customer_id,
            is_partial=True
        ).order_by("created_at")

        total_remaining = sum(c.remaining_amount for c in credits)

        if amount > total_remaining:
            messages.error(request, "Amount exceeds total remaining balance")
            return redirect("credit_list")

        remaining_amount = amount

        for credit in credits:
            if remaining_amount <= 0:
                break

            pay_amount = min(credit.remaining_amount, remaining_amount)

            # Create repayment
            Repayment.objects.create(
                credit_payment=credit,
                amount=pay_amount,
                repayment_method=method,
                upi_app=upi_app if method == "UPI" else None,
                card_type=card_type if method == "CARD" else None
            )

            # Update credit
            credit.remaining_amount -= pay_amount

            if credit.remaining_amount <= 0:
                credit.remaining_amount = 0
                credit.is_partial = False

            credit.save()

            remaining_amount -= pay_amount

        messages.success(request, "Customer repayment completed successfully")

    return redirect("credit_list")


from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.utils.dateparse import parse_date
from decimal import Decimal, InvalidOperation

from .models import Income, Expense


# ==========================
# INCOME SECTION
# ==========================

@login_required
@require_POST
def add_income(request):
    try:
        amount = Decimal(request.POST.get("amount", "0"))
        source = request.POST.get("source", "").strip()
        description = request.POST.get("description", "").strip()
        date = parse_date(request.POST.get("date"))

        if not amount or not source or not date:
            return JsonResponse({"status": "error", "message": "All required fields must be filled."})

        income = Income.objects.create(
            registration=request.user.registration,
            amount=amount,
            source=source,
            description=description,
            date=date
        )

        return JsonResponse({
            "status": "success",
            "id": income.id,
            "amount": str(income.amount),
            "source": income.source,
            "description": income.description,
            "date": income.date.strftime("%Y-%m-%d")
        })

    except (InvalidOperation, ValueError):
        return JsonResponse({"status": "error", "message": "Invalid data provided."})

from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from datetime import datetime, timedelta
from django.utils import timezone

@login_required
def income_list(request):

    incomes = Income.objects.filter(
        registration=request.user.registration
    )

    # ---- SEARCH ----
    search = request.GET.get("search")
    if search:
        incomes = incomes.filter(source__icontains=search)

    # ---- DATE FILTER ----
    filter_type = request.GET.get("filter")

    today = timezone.now().date()

    if filter_type == "today":
        incomes = incomes.filter(date=today)

    elif filter_type == "yesterday":
        yesterday = today - timedelta(days=1)
        incomes = incomes.filter(date=yesterday)

    elif filter_type == "week":
        week_start = today - timedelta(days=today.weekday())
        incomes = incomes.filter(date__gte=week_start)

    elif filter_type == "month":
        incomes = incomes.filter(date__month=today.month, date__year=today.year)

    elif filter_type == "year":
        incomes = incomes.filter(date__year=today.year)

    elif filter_type == "custom":
        start = request.GET.get("start")
        end = request.GET.get("end")

        if start and end:
            incomes = incomes.filter(date__range=[start, end])

    incomes = incomes.order_by("-date")

    data = [{
        "id": i.id,
        "amount": float(i.amount),
        "source": i.source,
        "description": i.description,
        "date": i.date.strftime("%Y-%m-%d")
    } for i in incomes]

    return JsonResponse({"data": data})

@login_required
@require_POST
def update_income(request, pk):
    try:
        income = get_object_or_404(
            Income,
            id=pk,
            registration=request.user.registration
        )

        income.amount = Decimal(request.POST.get("amount"))
        income.source = request.POST.get("source", "").strip()
        income.description = request.POST.get("description", "").strip()
        income.date = parse_date(request.POST.get("date"))

        income.save()

        return JsonResponse({"status": "updated"})

    except (InvalidOperation, ValueError):
        return JsonResponse({"status": "error", "message": "Invalid update data."})


@login_required
@require_POST
def delete_income(request, pk):
    income = get_object_or_404(
        Income,
        id=pk,
        registration=request.user.registration
    )
    income.delete()
    return JsonResponse({"status": "deleted"})


@login_required
def income_page(request):
    bok = Registration.objects.get(id=request.session['logg'])
    return render(request, "income.html", {"bok": bok})


# ==========================
# EXPENSE SECTION
# ==========================

@login_required
@require_POST
def add_expense(request):
    try:
        amount = Decimal(request.POST.get("amount", "0"))
        category = request.POST.get("category", "").strip()
        description = request.POST.get("description", "").strip()
        date = parse_date(request.POST.get("date"))

        if not amount or not category or not date:
            return JsonResponse({"status": "error", "message": "All required fields must be filled."})

        expense = Expense.objects.create(
            registration=request.user.registration,
            amount=amount,
            category=category,
            description=description,
            date=date
        )

        return JsonResponse({
            "status": "success",
            "id": expense.id,
            "amount": str(expense.amount),
            "category": expense.category,
            "description": expense.description,
            "date": expense.date.strftime("%Y-%m-%d")
        })

    except (InvalidOperation, ValueError):
        return JsonResponse({"status": "error", "message": "Invalid data provided."})


from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta
from .models import Expense


@login_required
def expense_list(request):

    expenses = Expense.objects.filter(
        registration=request.user.registration
    )

    # ---- SEARCH ----
    search = request.GET.get("search")
    if search:
        expenses = expenses.filter(category__icontains=search)

    # ---- DATE FILTER ----
    filter_type = request.GET.get("filter")

    today = timezone.now().date()

    if filter_type == "today":
        expenses = expenses.filter(date=today)

    elif filter_type == "yesterday":
        yesterday = today - timedelta(days=1)
        expenses = expenses.filter(date=yesterday)

    elif filter_type == "week":
        week_start = today - timedelta(days=today.weekday())
        expenses = expenses.filter(date__gte=week_start)

    elif filter_type == "month":
        expenses = expenses.filter(date__month=today.month, date__year=today.year)

    elif filter_type == "year":
        expenses = expenses.filter(date__year=today.year)

    elif filter_type == "custom":
        start = request.GET.get("start")
        end = request.GET.get("end")

        if start and end:
            expenses = expenses.filter(date__range=[start, end])

    expenses = expenses.order_by("-date")

    data = [{
        "id": e.id,
        "amount": float(e.amount),
        "category": e.category,
        "description": e.description,
        "date": e.date.strftime("%Y-%m-%d")
    } for e in expenses]

    return JsonResponse({"data": data})


@login_required
@require_POST
def update_expense(request, pk):
    try:
        expense = get_object_or_404(
            Expense,
            id=pk,
            registration=request.user.registration
        )

        expense.amount = Decimal(request.POST.get("amount"))
        expense.category = request.POST.get("category", "").strip()
        expense.description = request.POST.get("description", "").strip()
        expense.date = parse_date(request.POST.get("date"))

        expense.save()

        return JsonResponse({"status": "updated"})

    except (InvalidOperation, ValueError):
        return JsonResponse({"status": "error", "message": "Invalid update data."})


@login_required
@require_POST
def delete_expense(request, pk):
    expense = get_object_or_404(
        Expense,
        id=pk,
        registration=request.user.registration
    )
    expense.delete()
    return JsonResponse({"status": "deleted"})


@login_required
def expense_page(request):
    bok = Registration.objects.get(id=request.session['logg'])
    return render(request, "expense.html", {"bok": bok})

from django.shortcuts import render
from .models import Income, Expense
from django.db.models import Sum

from collections import defaultdict
from datetime import datetime, timedelta
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Sum
from .models import Income, Expense  # adjust if your models are in a different module

def inc_exp_reports(request):
    # ---------------------- DATE FILTER ----------------------
    selected_filter = request.GET.get('filter', 'today')
    start_date_str = request.GET.get('start')
    end_date_str = request.GET.get('end')
    today = timezone.localdate()

    start = end = today  # default

    if selected_filter == 'today':
        start = end = today
    elif selected_filter == 'yesterday':
        start = end = today - timedelta(days=1)
    elif selected_filter == 'week':
        start = today - timedelta(days=today.weekday())  # Monday
        end = start + timedelta(days=6)  # Sunday
    elif selected_filter == 'month':
        start = today.replace(day=1)
        if today.month == 12:
            end = today.replace(day=31)
        else:
            next_month_start = today.replace(month=today.month+1, day=1)
            end = next_month_start - timedelta(days=1)
    elif selected_filter == 'year':
        start = today.replace(month=1, day=1)
        end = today.replace(month=12, day=31)
    elif selected_filter == 'custom' and start_date_str and end_date_str:
        try:
            start = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            start = end = today

    # ---------------------- FILTER INCOME & EXPENSE ----------------------
    incomes = Income.objects.filter(date__gte=start, date__lte=end).order_by('-date')
    expenses = Expense.objects.filter(date__gte=start, date__lte=end).order_by('-date')

    # ---------------------- AGGREGATE TOTALS ----------------------
    total_income = incomes.aggregate(total=Sum('amount'))['total'] or 0
    total_expense = expenses.aggregate(total=Sum('amount'))['total'] or 0
    balance = total_income - total_expense

    # ---------------------- DAILY TREND ----------------------
    daily_income_trend = defaultdict(int)
    for inc in incomes:
        daily_income_trend[inc.date] += inc.amount

    daily_expense_trend = defaultdict(int)
    for exp in expenses:
        daily_expense_trend[exp.date] += exp.amount

    daily_trend_json = [
        {
            "date": date.strftime("%Y-%m-%d"),
            "income": daily_income_trend.get(date, 0),
            "expense": daily_expense_trend.get(date, 0),
        }
        for date in sorted(set(list(daily_income_trend.keys()) + list(daily_expense_trend.keys())))
    ]

    # ---------------------- CONTEXT ----------------------
    context = {
        "selected_filter": selected_filter,
        "start_date": start,
        "end_date": end,
        "incomes": incomes,
        "expenses": expenses,
        "total_income": total_income,
        "total_expense": total_expense,
        "balance": balance,
        "daily_trend_json": daily_trend_json,
    }

    return render(request, "inc_exp_reports.html", context)


from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, ExpressionWrapper, DecimalField
from django.utils import timezone
from datetime import timedelta

from .models import OrderItem, Product

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, DecimalField, Min
from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta

@login_required
def product_sales_summary(request):
    bok = Registration.objects.get(id=request.session['logg'])
    user = request.user

    date_filter = request.GET.get("filter", "daily")
    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")
    product_name = request.GET.get("product")

    today = timezone.now().date()

    # Base queryset
    order_items = OrderItem.objects.filter(order__created_by=user)

    # ---------------- DATE FILTER ---------------- #

    if date_filter == "daily":
        order_items = order_items.filter(order__created_at__date=today)
    elif date_filter == "yesterday":
        yesterday = today - timedelta(days=1)
        order_items = order_items.filter(order__created_at__date=yesterday)

    elif date_filter == "weekly":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        order_items = order_items.filter(order__created_at__date__range=[start, end])

    elif date_filter == "monthly":
        order_items = order_items.filter(
            order__created_at__year=today.year,
            order__created_at__month=today.month
        )

    elif date_filter == "yearly":
        order_items = order_items.filter(order__created_at__year=today.year)

    elif date_filter == "custom":
        if from_date:
            order_items = order_items.filter(order__created_at__date__gte=from_date)
        if to_date:
            order_items = order_items.filter(order__created_at__date__lte=to_date)

    # ---------------- PRODUCT FILTER (BY NAME) ---------------- #

    if product_name and product_name != "all":
        order_items = order_items.filter(product__name=product_name)

    # ---------------- COMBINE SAME PRODUCTS ---------------- #

    product_summary = (
        order_items
        .values("product__name")   # group only by name
        .annotate(
            total_quantity=Sum("quantity"),
            total_amount=Sum(
                F("quantity") * F("price"),
                output_field=DecimalField(max_digits=12, decimal_places=2)
            )
        )
        .order_by("product__name")
    )

    # ---------------- GRAND TOTAL ---------------- #

    totals = order_items.aggregate(
        total_qty=Sum("quantity"),
        grand_total=Sum(
            F("quantity") * F("price"),
            output_field=DecimalField(max_digits=12, decimal_places=2)
        )
    )

    # ---------------- UNIQUE PRODUCTS FOR DROPDOWN ---------------- #

    products = (
        Product.objects
        .values_list("name", flat=True)
        .distinct()
        .order_by("name")
    )

    context = {
        "product_summary": product_summary,
        "total_products_sold": totals["total_qty"] or 0,
        "grand_total_amount": totals["grand_total"] or 0,
        "products": products,
        "selected_filter": date_filter,
        "selected_product": product_name,
        "bok":bok,
    }

    return render(request, "product_sales_summary.html", context)



from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from .models import EmployeeOrder, EmployeeOrderItem, Product, Category, Registration
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from .models import Registration, Product, Category, EmployeeOrder, EmployeeOrderItem
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from .models import Registration, Category, Product, EmployeeOrder, EmployeeOrderItem
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from .models import Registration, ProductSupplier, Category, EmployeeOrder, EmployeeOrderItem

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from .models import Registration, Product, Category, EmployeeOrder, EmployeeOrderItem
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from .models import Registration, Product, Category, EmployeeOrder, EmployeeOrderItem

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone

from .models import Registration, Product, Category, EmployeeOrder, EmployeeOrderItem

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from .models import Product, Category, Registration, EmployeeOrder, EmployeeOrderItem

import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from .models import Registration, Category, Product, EmployeeOrder, EmployeeOrderItem
import json

# -----------------------------
# Employee Product Assign Page
# -----------------------------
@login_required
def employee_product_assign(request, product_id=None):
    try:
        registration = Registration.objects.get(id=request.session.get('logg'), User_role='employee')
    except Registration.DoesNotExist:
        messages.error(request, "Invalid session user or not an employee.")
        return redirect('login')

    user = registration.user

    # Suppliers for selection
    users = Registration.objects.filter(User_role='supplier')

    # Categories created by this employee
    categories = Category.objects.filter(created_by=user, is_available=True)

    product = None
    if product_id:
        product = get_object_or_404(Product, id=product_id, created_by=user)

    # Handle product form submission
    if request.method == "POST" and 'product_submit' in request.POST:
        user_id = request.POST.get("created_by")
        category_id = request.POST.get("category")
        name = request.POST.get("name", "").strip()
        price = request.POST.get("price")
        stock = int(request.POST.get("stock") or 1)
        description = request.POST.get("description", "")
        image = request.FILES.get("image")

        if not user_id or not category_id or not name or not price:
            messages.error(request, "Missing required fields.")
            return redirect(request.path)

        try:
            price = float(price)
            employee = Registration.objects.get(id=user_id, User_role='employee')

            with transaction.atomic():
                if product:
                    # Update existing product
                    product.created_by = employee.user
                    product.category_id = category_id
                    product.name = name
                    product.price = price
                    product.stock = stock
                    product.description = description
                    if image:
                        product.image = image
                    product.save()
                else:
                    # Create new product
                    Product.objects.create(
                        created_by=employee.user,
                        category_id=category_id,
                        name=name,
                        price=price,
                        stock=stock,
                        description=description,
                        image=image,
                        is_available=True
                    )
            messages.success(request, "Product saved successfully.")
            return redirect(request.path)
        except Exception as e:
            messages.error(request, f"Error: {str(e)}")
            return redirect(request.path)

    # Prepare categories with products for display
    categories_with_products = [
        {
            'category': category,
            'products': category.products.filter(is_available=True).order_by('name')
        }
        for category in categories
    ]

    return render(request, "employee_product_assign.html", {
        "users": users,
        "categories_with_products": categories_with_products,
        "product": product,
        "bok": registration,
    })


# -----------------------------
# Employee Checkout API
# -----------------------------
@login_required
def api_checkout(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request method."})

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"success": False, "error": "Invalid JSON."})

    supplier_id = data.get("supplier_id")
    payment_type = data.get("payment_type")
    card_type = data.get("card_type")
    upi_type = data.get("upi_type")
    items = data.get("items", [])

    if not supplier_id or not payment_type or not items:
        return JsonResponse({"success": False, "error": "Missing required fields."})

    try:
        supplier = Registration.objects.get(id=supplier_id, User_role='supplier')
    except Registration.DoesNotExist:
        return JsonResponse({"success": False, "error": "Invalid supplier selected."})

    try:
        with transaction.atomic():
            total_amount = sum(float(item['price']) * int(item['quantity']) for item in items)

            # Allocate payment amounts
            cash_amount = card_amount = upi_amount = credit_due_amount = None
            if payment_type == 'cash':
                cash_amount = total_amount
            elif payment_type == 'card':
                card_amount = total_amount
            elif payment_type == 'upi':
                upi_amount = total_amount
            elif payment_type == 'credit':
                credit_due_amount = total_amount

            # Save EmployeeOrder
            order = EmployeeOrder.objects.create(
                created_by=supplier,
                total_amount=total_amount,
                payment_type=payment_type,
                card_type=card_type if payment_type == 'card' else None,
                upi_type=upi_type if payment_type == 'upi' else None,
                cash_amount=cash_amount,
                card_amount=card_amount,
                upi_amount=upi_amount,
                credit_due_amount=credit_due_amount,
                status='pending',
                is_active=True
            )

            # Save order items
            for item in items:
                product = Product.objects.get(id=item['product_id'])
                EmployeeOrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=item['quantity'],
                    price=item['price']
                )

        return JsonResponse({"success": True, "order_id": order.id})

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})

from django.shortcuts import render
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta
from django.core.paginator import Paginator
from .models import EmployeeOrder

def employee_order_list(request):
    bok = Registration.objects.get(id=request.session['logg'])
    # Base Queryset
    orders_list = EmployeeOrder.objects.filter(is_active=True).order_by('-created_at')

    # --- 1. SEARCH FILTER ---
    search_query = request.GET.get('search', '')
    if search_query:
        orders_list = orders_list.filter(
            Q(id__icontains=search_query) | 
            Q(created_by__First_name__icontains=search_query)
        )

    # --- 2. DATE FILTERS ---
    date_range = request.GET.get('date_range', '')
    today = timezone.now().date()

    if date_range == 'today':
        orders_list = orders_list.filter(created_at__date=today)
    elif date_range == 'yesterday':
        orders_list = orders_list.filter(created_at__date=today - timedelta(days=1))
    elif date_range == 'weekly':
        orders_list = orders_list.filter(created_at__date__gte=today - timedelta(days=7))
    elif date_range == 'monthly':
        orders_list = orders_list.filter(created_at__month=today.month, created_at__year=today.year)
    elif date_range == 'yearly':
        orders_list = orders_list.filter(created_at__year=today.year)
    elif date_range == 'custom':
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        if start_date and end_date:
            orders_list = orders_list.filter(created_at__date__range=[start_date, end_date])

    # --- 3. PAGINATION ---
    # Show 10 orders per page
    paginator = Paginator(orders_list, 10) 
    page_number = request.GET.get('page')
    orders_obj = paginator.get_page(page_number)

    context = {
        'orders': orders_obj,
        'total_count': orders_list.count(),
        'bok':bok,
    }
    return render(request, 'order_list.html', context)

# VIEW SINGLE ORDER DETAILS
def employee_order_detail(request, order_id):
    order = get_object_or_404(EmployeeOrder, id=order_id, is_active=True)
    return render(request, 'order_detail.html', {'order': order})

# EDIT ORDER
def employee_order_edit(request, order_id):
    order = get_object_or_404(EmployeeOrder, id=order_id, is_active=True)
    if request.method == "POST":
        form = EmployeeOrderForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            return redirect('employee_order_list')
    else:
        form = EmployeeOrderForm(instance=order)
    return render(request, 'order_edit.html', {'form': form, 'order': order})

# DELETE ORDER (soft delete)
def employee_order_delete(request, order_id):
    order = get_object_or_404(EmployeeOrder, id=order_id)
    order.is_active = False  # soft delete
    order.save()
    return redirect('employee_order_list')


from django.shortcuts import render
from django.http import HttpResponseForbidden
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q
from django.core.paginator import Paginator
from .models import EmployeeOrder

def order_from_canteen(request):
    bok = Registration.objects.get(id=request.session['logg'])
    orders_list = EmployeeOrder.objects.filter(is_active=True).order_by('-created_at')

    # --- 1. SEARCH FILTER ---
    search_query = request.GET.get('search', '')
    if search_query:
        orders_list = orders_list.filter(
            Q(id__icontains=search_query) | 
            Q(created_by__First_name__icontains=search_query)
        )

    # --- 2. DATE FILTERS ---
    date_range = request.GET.get('date_range', '')
    today = timezone.now().date()

    if date_range == 'today':
        orders_list = orders_list.filter(created_at__date=today)
    elif date_range == 'yesterday':
        orders_list = orders_list.filter(created_at__date=today - timedelta(days=1))
    elif date_range == 'weekly':
        orders_list = orders_list.filter(created_at__date__gte=today - timedelta(days=7))
    elif date_range == 'monthly':
        orders_list = orders_list.filter(created_at__month=today.month, created_at__year=today.year)
    elif date_range == 'yearly':
        orders_list = orders_list.filter(created_at__year=today.year)
    elif date_range == 'custom':
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        if start_date and end_date:
            orders_list = orders_list.filter(created_at__date__range=[start_date, end_date])

    # --- 3. PAGINATION ---
    # Show 10 orders per page
    paginator = Paginator(orders_list, 10) 
    page_number = request.GET.get('page')
    orders_obj = paginator.get_page(page_number)

    context = {
        'orders': orders_obj,
        'total_count': orders_list.count(),
        'search_query': search_query, # Useful for keeping search text in the input box
        'date_range': date_range,
        "bok":bok,
    }
    
    return render(request, 'order_from_canteen.html', context)


from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from .models import EmployeeOrder

def canteen_order_detail_api(request, order_id):
    # Use prefetch_related to get items and products in one go (optimization)
    order = get_object_or_404(EmployeeOrder.objects.prefetch_related('items__product'), id=order_id)
    
    items_list = []
    for item in order.items.all():
        items_list.append({
            "product_name": item.product.name,
            "quantity": item.quantity,
            "price": float(item.price) if item.price else 0.0
        })

    data = {
        "id": order.id,
        "user": order.created_by.First_name if order.created_by else "Guest User",
        # Correct Python format: %d (day), %b (month name), %Y (year), %I:%M %p (12-hour time)
        "created_at": order.created_at.strftime("%d %b %Y %I:%M %p"),
        "items": items_list,
        "total": float(order.total_amount),
        "payment_method": order.get_payment_type_display()
    }
    return JsonResponse(data)


from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse
from django.db import transaction
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from .models import CreditPayment, CreditRepayment, CreditAccount, Order, Customer  # adjust import

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.urls import reverse
from django.db import transaction
from decimal import Decimal
from .models import Customer, CreditPayment, CreditRepayment, CreditAccount, Order
from decimal import Decimal
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.db import transaction
from django.urls import reverse
from .models import Customer, CreditPayment, CreditRepayment, CreditAccount, Order

from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.db import transaction
from .models import Customer, CreditPayment, CreditRepayment

from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.db import transaction
from .models import Customer, CreditPayment, CreditRepayment

from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.db import transaction
from .models import Customer, CreditPayment, CreditRepayment


@login_required
@transaction.atomic
def repay_credit_amount(request):
    customers = Customer.objects.all()

    # Build a list of customers with their total remaining credit
    customers_with_credit = []
    for customer in customers:
        # Total credit amounts for this customer
        total_credit = CreditPayment.objects.filter(order__customer=customer).aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')

        # Total repaid amount
        total_repaid = CreditRepayment.objects.filter(
            credit_payment__order__customer=customer
        ).aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')

        # Remaining credit
        total_remaining = max(total_credit - total_repaid, Decimal('0.00'))

        customers_with_credit.append({
            "customer": customer,
            "remaining_credit": total_remaining.quantize(Decimal('0.01'))
        })

    if request.method == "POST":
        customer_id = request.POST.get("customer_id")
        repay_amount = request.POST.get("amount")
        method = request.POST.get("repayment_method")
        upi_app = request.POST.get("upi_app") or None
        card_type = request.POST.get("card_type") or None

        if not repay_amount:
            messages.error(request, "Please enter a repayment amount.")
            return redirect(reverse("repay_credit_amount"))

        try:
            repay_amount = Decimal(repay_amount)
        except:
            messages.error(request, "Invalid amount entered.")
            return redirect(reverse("repay_credit_amount"))

        if repay_amount <= 0:
            messages.error(request, "Repayment amount must be greater than 0.")
            return redirect(reverse("repay_credit_amount"))

        customer = get_object_or_404(Customer, pk=customer_id)

        # Fetch all pending CreditPayments for this customer
        all_credits = CreditPayment.objects.filter(order__customer=customer).select_related('order', 'credit_account')
        pending_credits = [cp for cp in all_credits if cp.remaining_amount > Decimal('0.00')]

        if not pending_credits:
            messages.info(request, f"No pending credits for {customer.name}.")
            return redirect(reverse("repay_credit_amount"))

        total_applied = Decimal('0.00')
        amount_left = repay_amount

        for credit_payment in pending_credits:
            if amount_left <= 0:
                break

            apply_amount = min(credit_payment.remaining_amount, amount_left)

            # Create repayment record
            CreditRepayment.objects.create(
                order=credit_payment.order,
                credit_payment=credit_payment,
                repayment_method=method,
                upi_app=upi_app if method == 'UPI' else None,
                card_type=card_type if method == 'CARD' else None,
                amount=apply_amount
            )

            # Update CreditAccount used_credit
            acct = credit_payment.credit_account
            if acct:
                acct.used_credit = max(acct.used_credit - apply_amount, Decimal('0.00'))
                acct.save(update_fields=['used_credit'])

            # Update Order pending_amount
            order = credit_payment.order
            order.pending_amount = max(order.pending_amount - apply_amount, Decimal('0.00'))
            order.save(update_fields=['pending_amount'])

            # Update CreditPayment partial status
            credit_payment.update_status()

            total_applied += apply_amount
            amount_left -= apply_amount

        messages.success(request, f"?{total_applied} applied to {customer.name}'s pending credits.")
        return redirect(reverse("repay_credit_amount"))

    context = {
        "customers_with_credit": customers_with_credit,
    }
    return render(request, "repay_credit_amount.html", context)



from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils import timezone
from django.contrib.auth.decorators import login_required

from .models import (
    ProductSupplier,
    SupplierOrder,
    SupplierOrderItem,
    CategorySupplier,
    Registration
)

from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone

from .models import (
    ProductSupplier,
    SupplierOrder,
    SupplierOrderItem,
    CategorySupplier,
    Registration
)


import json
from decimal import Decimal

from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone

from .models import (
    ProductSupplier,
    SupplierOrder,
    SupplierOrderItem,
    CategorySupplier,
    Registration
)


# =========================================================
# TEMPLATE VIEW (LOAD PAGE)
# =========================================================
@login_required
def supplier_product_assign(request):

    users = Registration.objects.exclude(User_role__in=['staff', 'admin'])
    categories = CategorySupplier.objects.filter(is_available=True).order_by('name')
    products = ProductSupplier.objects.filter(is_available=True).order_by("name")

    return render(request, "supplier_product_assign.html", {
        "users": users,
        "categories": categories,
        "products": products,
    })


# =========================================================
# API CHECKOUT (JSON BASED)
# =========================================================
@login_required
def api_checkoutt(request):

    if request.method != "POST":
        return JsonResponse({"error": "Only POST allowed"}, status=405)

    try:
        data = json.loads(request.body)

        supplier_id = data.get("supplier_id")
        payment_type = data.get("payment_type")
        card_type = data.get("card_type")
        upi_type = data.get("upi_type")
        items = data.get("items")

        # ----------------------------
        # BASIC VALIDATION
        # ----------------------------
        if not supplier_id:
            return JsonResponse({"error": "Supplier not selected"}, status=400)

        if not payment_type:
            return JsonResponse({"error": "Payment type required"}, status=400)

        if not items or len(items) == 0:
            return JsonResponse({"error": "Cart is empty"}, status=400)

        with transaction.atomic():

            total_amount = Decimal("0.00")

            # ----------------------------
            # CREATE ORDER
            # ----------------------------
            order = SupplierOrder.objects.create(
                created_by_id=supplier_id,
                payment_type=payment_type,
                card_type=card_type if payment_type == "card" else None,
                upi_type=upi_type if payment_type == "upi" else None,
                status="completed",
                is_active=True,
                created_at=timezone.now()
            )

            # ----------------------------
            # PROCESS ITEMS
            # ----------------------------
            for item in items:

                product_id = item.get("product_id")
                quantity = int(item.get("quantity", 0))
                price = Decimal(str(item.get("price", 0)))

                if not product_id or quantity <= 0:
                    return JsonResponse({"error": "Invalid cart item"}, status=400)

                product = get_object_or_404(ProductSupplier, id=product_id)

                # STOCK CHECK
                if quantity > product.stock:
                    return JsonResponse({
                        "error": f"Not enough stock for {product.name}"
                    }, status=400)

                # CREATE ORDER ITEM
                SupplierOrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    price=price
                )

                # DEDUCT STOCK
                product.stock -= quantity
                product.save()

                total_amount += price * quantity

            # ----------------------------
            # PAYMENT BREAKDOWN
            # ----------------------------
            order.total_amount = total_amount

            if payment_type == "cash":
                order.cash_amount = total_amount

            elif payment_type == "card":
                order.card_amount = total_amount

            elif payment_type == "upi":
                order.upi_amount = total_amount

            elif payment_type == "credit":
                order.credit_due_amount = total_amount

            order.save()

        return JsonResponse({
            "success": True,
            "order_id": order.id,
            "total": float(order.total_amount)
        })

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON format"}, status=400)

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)



from rest_framework.views import APIView
from rest_framework.response import Response
from decimal import Decimal
from .models import Order, OrderItem

class SyncOrderView(APIView):
    def post(self, request):
        try:
            data = request.data

            order, created = Order.objects.update_or_create(
                bill_id=data['bill_id'],
                defaults={
                    "token_no": data.get("token_no", 0),
                    "payment_method": data.get("payment_method", "CASH"),
                    "discount": Decimal(str(data.get("discount", 0))),
                    "service_charge": Decimal(str(data.get("service_charge", 0))),
                    "round_off": Decimal(str(data.get("round_off", 0))),
                    "sgst_amount": Decimal(str(data.get("sgst_amount", 0))),
                    "cgst_amount": Decimal(str(data.get("cgst_amount", 0))),
                }
            )

            order.items.all().delete()

            for item in data.get("items", []):
                try:
                    OrderItem.objects.create(
                        order=order,
                        product_id=item.get("product_id"),
                        quantity=item.get("quantity"),
                        price=Decimal(str(item.get("price", 0)))
                    )
                except:
                    continue

            return Response({"status": "synced"})

        except Exception as e:
            return Response({"error": str(e)})