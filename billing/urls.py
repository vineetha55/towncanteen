from django.urls import path
from . import views
from django.contrib import admin
from .views import  admin_home
from django.urls import path
from django.contrib import admin
from django.db import models
from django.contrib.auth.models import User
from .views import SyncOrderView

urlpatterns = [
    path('',views.home,name = 'home'),
    path('home',views.home,name = 'home'),
    path('adminn',views.admin_rg,name = 'adminn'),
    path('delete_admin', views.delete_admin, name='delete_admin'),
    path('edit_admin', views.edit_admin, name='edit_admin'),
    path('admin_rg',views.admin_rg, name='admin_rg'),
    path('bnb', views.bnb, name='bnb'),
    path('del_admin/<id>', views.del_admin, name='del_admin'),
    path('edit_admin',views.edit_admin, name='edit_admin'),
    path('logged_out', views.logged_out, name='logged_out'),
    path('login/',views.login,name = 'login'),
    path('logout', views.logout, name='logout'),
    path('admin_home',views.admin_home, name='admin_home'),
    path('adminn_details', views.adminn_details, name='adminn_details'),
    path('register_employee', views.register_employee, name='register_employee'),
    path('employeess', views.employeess, name='employeess'),
    path('employee_home', views.employee_home, name='employee_home'),
    path('update_employee/', views.update_employee, name='update_employee'),
    path('del_employee/<id>', views.del_employee, name='del_employee'),
    path('register_supplier', views.register_supplier, name='register_supplier'),
    path('supplier', views.supplier, name='supplier'),
    path('supplier_home', views.supplier_home, name='supplier_home'),
    path('update_supplier/', views.update_supplier, name='update_supplier'),
    path('del_supplier/<id>', views.del_supplier, name='del_supplier'),
    path('product', views.product, name='product'),

       path('check/', views.check, name='check'),
        path('categories/', views.category_list, name='category_list'),
    path('categories/add/', views.category_add, name='category_add'),
    path('categories/<int:pk>/edit/', views.category_edit, name='category_edit'),
 path('category/delete/<int:pk>/', views.category_delete, name='category_delete'),
    # Product CRUD
    path('products/', views.product_list, name='product_list'),
    path('products/add/', views.product_add, name='product_add'),
    path('products/<int:pk>/edit/', views.product_edit, name='product_edit'),

    path('product_edit_availabilty/<int:pk>/', views.product_edit_availabilty, name='product_edit_availabilty'),



 path('product/delete/<int:pk>/', views.product_delete, name='product_delete'),

    path('employeess', views.employeess, name='employeess'),

    path('submit-order/', views.submit_order, name='submit_order'),

    path('order_list_view', views.order_list_view, name='order_list_view'),

    path('delete_order/<int:order_id>/', views.delete_order, name='delete_order'),


path('print_order/<int:order_id>/', views.print_order, name='print_order'),
            path('gst-settings/', views.gst_settings_view, name='gst_settings'),


path('full_report_view', views.full_report_view, name='full_report_view'),

path('daily_collection_statement', views.daily_collection_statement, name='daily_collection_statement'),
                path('register_staff/', views.register_staff, name='register_staff'),
path('update_staff/<int:staff_id>/', views.update_staff, name='update_staff'),

    path('staff_list/', views.staff_list, name='staff_list'),
path('delete_staff/<int:staff_id>/', views.delete_staff, name='delete_staff'),

                    path('staff_login/', views.staff_login, name='staff_login'),
                                        path('staff_dashboard/', views.staff_dashboard, name='staff_dashboard'),



                                            path('staff_logout', views.staff_logout, name='staff_logout'),
        path("download_database/",views.download_database,name="download_database"),

    path('search-customer/', views.search_customer, name='search_customer'),
    path('staff/login/', views.staff_login, name='staff_login'),
    path('staff_pos/', views.staff_pos, name='staff_pos'),
                        path('staff_pos', views.staff_pos, name='staff_pos'),
                            path('submit-orderr/', views.submit_orderr, name='submit_orderr'),


                    path('staff_order/', views.staff_order, name='staff_order'),
                                     path("download_now/",views.download_now,name="download_now"),
path('print-bill/<int:order_id>/', views.print_bill, name='print_bill'),
path('get_order/<int:order_id>/', views.get_order, name='get_order'),

 path('staff_print_bill/<int:order_id>/', views.staff_print_bill, name='staff_print_bill'),
 path('pos_view/', views.pos_view, name='pos_view'),

       path("download_device_app/",views.download_device_app,name="download_device_app"),

           # urls.py
path('order_picked/<int:order_id>/', views.order_picked, name='order_picked'),
     path("fetch_new_orders/",views.fetch_new_orders,name="fetch_new_orders"),  
         path("daily-balance/", views.daily_balance_page, name="daily_balance_page"),
    path("get_daily_balance/", views.get_daily_balance, name="get_daily_balance"),  
# path('pos/edit-order/', views.edit_order, name='edit_order'),
# path('edit_order/<int:order_id>/', views.edit_order, name='edit_order'),

path('users/', views.all_users_page, name='all_users_page'),
    path('users/<int:user_id>/balances/', views.user_daily_balances, name='user_daily_balances'),
    path('balances/<int:balance_id>/edit/', views.edit_balance, name='edit_balance'),
# urls.py

    path('all_orders_page/', views.all_orders_page, name='all_orders_page'),
    # path('user_orders/<int:reg_id>/', views.user_orders_page, name='user_orders_page'),

    # path('orders/edit/<int:order_id>/', views.edit_order, name='edit_order'),
  

    # Order Items
    path('order-items/edit/<int:item_id>/', views.edit_order_item, name='edit_order_item'),
    path('order-items/delete/<int:item_id>/', views.delete_order_item, name='delete_order_item'),


    path('daily-balance/', views.daily_balance_page, name='daily_balance_page'),
    path('daily-balance/get/', views.get_daily_balance, name='get_daily_balance'),
    path('daily-balance/add-cash/', views.add_manual_cash, name='add_manual_cash'),
    path('daily-balance/logs/', views.get_manual_cash_logs, name='get_manual_cash_logs'),

    path('daily-balance/delete-cash/', views.delete_manual_cash, name='delete_manual_cash'),

 path('expenses/', views.get_expense_logs, name='get_expense_logs'),
path('expenses/add/', views.add_expense, name='add_expense'),
path('expenses/delete/', views.delete_expense, name='delete_expense'),

    path('pending_orders/', views.pending_orders, name='pending_orders'),

path('print/<int:order_id>/', views.print_bill, name='print_bill'),
    path('orders/<int:order_id>/details/', views.order_details_view, name='order_details'),

    path('customer-search/', views.customer_search_api, name='customer_search_api'),

    
    path('deposit/', views.deposit, name='deposit'),

path('balances/', views.list_balances_view, name='list_balances'),

    path('update-balance/<int:pk>/', views.update_balance_view, name='update_balance'),



    path('cashin-create-balances/', views.cashin_create_balances, name='cashin_create_balances'),
    path('cashout-create-balances/', views.cashout_create_balances, name='cashout_create_balances'),

    # --------------------------------------------------------
    # CASH IN CRUD
    # --------------------------------------------------------
    path('cashin/', views.cashin_list, name='cashin_list'),
    path('cashin/create/', views.cashin_create, name='cashin_create'),
    path('cashin/<int:pk>/edit/', views.cashin_update, name='cashin_update'),
    path('cashin/<int:pk>/delete/', views.cashin_delete, name='cashin_delete'),
    path('cashin_create_balances', views.cashin_create_balances, name='cashin_create_balances'),
    # --------------------------------------------------------
    # CASH OUT CRUD
    # --------------------------------------------------------
    path('cashout/', views.cashout_list, name='cashout_list'),
    path('cashout/create/', views.cashout_create, name='cashout_create'),
    path('cashout/<int:pk>/edit/', views.cashout_update, name='cashout_update'),
    path('cashout/<int:pk>/delete/', views.cashout_delete, name='cashout_delete'),
     path('cashout_create_balances', views.cashout_create_balances, name='cashout_create_balances'),
    path('reports/', views.reports, name='reports'),


    path('customer_list', views.customer_list, name='customer_list'),
    path('customers/add/', views.add_customer, name='add_customer'),
    
    path('customers/edit/<int:pk>/', views.edit_customer, name='edit_customer'),
    path('customers/delete/<int:pk>/', views.delete_customer, name='delete_customer'),
path("add-customer-ajax/", views.add_customer_ajax, name="add_customer_ajax"),

      path('save_pending_payment', views.save_pending_payment, name='save_pending_payment'),
      path('save-split-payment/', views.save_split_payment, name='save_split_payment'),
    # endpoint used by frontend to fetch existing pending payments (optional)
    path('api/order/<int:order_id>/pending-payments/', views.get_pending_payments_for_order, name='get_pending_payments_for_order'),


    # path('split-payment/<int:payment_id>/edit/', views.edit_split_payment_view, name='edit_split_payment'),
    # path('split-payment/<int:payment_id>/repay/', views.repay_split_payment_view, name='repay_split_payment'),
     path('repay-split-payment/', views.repay_split_payment, name='repay_split_payment'),



         path('save-split-payment/', views.save_split_payment, name='save_split_payment'),

    # Edit an existing split payment
    path('edit-split-payment/', views.update_split_payment, name='edit_split_payment'),

    # Repay pending balance with selected payment methods (Cash, Card, UPI)
    path('repay-split-payment/', views.repay_split_payment, name='repay_split_payment'),

    # Get pending payments for a specific order
    path('pending-payments/<int:order_id>/', views.get_pending_payments_for_order, name='get_pending_payments_for_order'),

         path('credit_list', views.credit_list, name='credit_list'),
    path('credit/repay/', views.repay_credit, name='repay-credit'),
path('credit_repayment_edit/<int:pk>/edit/', views.credit_repayment_edit, name='credit_repayment_edit'),

    path("credit-payments/<int:pk>/delete/", views.credit_delete, name="credit_delete"),


path('delete-balance/<int:pk>/', views.delete_balance_view, name='delete_balance'),


    # Submit shift (POST) — expects shift_id
    path('close_shift_view/', views.close_shift_view, name='close_shift_view'),
  path('close-shift/', views.close_shift_view, name='close_shift_view'),


# urls.py

path("shift/edit/<int:shift_id>/", views.edit_shift, name="edit_shift"),
path("shift/delete/<int:shift_id>/", views.delete_shift, name="delete_shift"),

      path('shift-history/', views.shift_history_view, name='shift_history_view'),

      path('order_management/', views.order_management, name='order_management'),






path("orders/manage/", views.order_management, name="order_management"),
# path("orders/delete/<int:order_id>/", views.delete_order, name="delete_order"),







              path('category_supplier_list/', views.category_supplier_list, name='category_supplier_list'),
    path('category_supplier/add/', views.category_supplier_add, name='category_supplier_add'),
    path('category_supplier/<int:pk>/edit/', views.category_supplier_edit, name='category_supplier_edit'),
 path('category_supplier/delete/<int:pk>/', views.category_supplier_delete, name='category_supplier_delete'),



  path('pos_view_supplier/', views.pos_view_supplier, name='pos_view_supplier'),

  path('product_supplier_list/', views.product_supplier_list, name='product_supplier_list'),

    # Add Product Supplier
    path('product-suppliers/add/', views.product_supplier_add, name='product_supplier_add'),

    # Edit Product Supplier
    path('product-suppliers/edit/<int:pk>/', views.product_supplier_edit, name='product_supplier_edit'),
 path('product_supplier/delete/<int:pk>/', views.product_supplier_delete, name='product_supplier_delete'),
    path('api/checkout/', views.api_checkout, name='api_checkout'),

 path("supplier_product_assign", views.supplier_product_assign, name="supplier_product_assign"),
 path("supplier-products/add/", views.supplier_product_add, name="supplier_product_add"),
    path("supplier-products/", views.supplier_product_list, name="supplier_product_list"),

path('supplier_order/<int:order_id>/details/', views.supplier_order_details, name='supplier_order_details'),
    path("supplier_transactions/", views.supplier_transactions, name="supplier_transactions"),
    path('supplier/product/edit/<int:product_id>/', views.supplier_product_edit, name='supplier_product_edit'),
path('supplier/delete/<int:pk>/', views.supplier_order_delete, name='supplier_order_delete'),
    path("supplier_product_list_all/", views.supplier_product_list_all, name="supplier_product_list_all"),

path('supplier_reports_canteen/', views.supplier_reports_canteen, name='supplier_reports_canteen'),
path('supplier_reports/', views.supplier_reports, name='supplier_reports'),

    path("orders/<int:pk>/details/", views.order_details, name="order_details"),
    path("fetch_new_orders/", views.fetch_new_orders, name="fetch_new_orders"),
    path("cancel-order/", views.cancel_order, name="cancel_order"),

 path("cancel-order/", views.cancel_order, name="cancel_order"),

      path("orders/", views.order_list_view, name="order_list"),
    path("orders/<int:pk>/details/", views.order_details),
    path("orders/cancel/", views.cancel_order, name="cancel_order"),
        path("orders/cancelled/", views.cancelled_orders_view, name="cancelled_orders_view"),


     path("cancel-order/", views.cancel_order, name="cancel_order"),

      path("orders/", views.order_list_view, name="order_list"),
    path("orders/<int:pk>/details/", views.order_details),
    path("orders/cancel/", views.cancel_order, name="cancel_order"),
        path("orders/cancelled/", views.cancelled_orders_view, name="cancelled_orders_view"),



            path("order_management/", views.order_management, name="order_management"),

    path('orders/delete/<int:order_id>/', views.delete_order, name='delete_order'),
        path(
        'cancelled-order/<int:cancelled_order_id>/edit/',
        views.edit_cancelled_order,
        name='edit_cancelled_order'
    ),

    # Delete a CancelledOrder
    path(
        'cancelled-order/<int:cancelled_order_id>/delete/',
        views.delete_cancelled_order,
        name='delete_cancelled_order'
    ),
path('orders/edit/<int:order_id>/', views.edit_order, name='edit_order'),
    path('bulk_delete_orders/', views.bulk_delete_orders, name='bulk_delete_orders'),


# ==================================================
# WASTAGE MANAGEMENT URLS
# ==================================================

# Pages
    path("wastage/add/", views.wastage_add_page, name="wastage_add_page"),
    path("wastage/list/", views.wastage_list_api, name="wastage_list_api"),
    path("wastage/list-page/", views.wastage_list_page, name="wastage_list_page"),
    path("wastage/create/", views.wastage_create, name="wastage_create"),
    path("wastage/edit/<int:id>/", views.wastage_edit_page, name="wastage_edit_page"),
    path("wastage/update/<int:id>/", views.wastage_update, name="wastage_update"),
    path("wastage/delete/<int:id>/", views.wastage_delete, name="wastage_delete"),

path('customer-repay/', views.customer_repay, name='customer_repay'),
        path('wastage_reports', views.wastage_reports, name='wastage_reports'),




path('credit-list/', views.credit_list, name='credit_list'),
path('repay-credit/', views.repay_credit, name='repay-credit'),
path('customer-repay/', views.customer_repay, name='customer_repay'),
path('credit-delete/<int:pk>/', views.credit_delete, name='credit_delete'),




    # Income
    path('income/add/', views.add_income, name='add_income'),
    path('income/list/', views.income_list, name='income_list'),
    path('income/update/<int:pk>/', views.update_income, name='update_income'),
    path('income/delete/<int:pk>/', views.delete_income, name='delete_income'),

    # Expense
    path('expense/add/', views.add_expense, name='add_expense'),
    path('expense/list/', views.expense_list, name='expense_list'),
    path('expense/update/<int:pk>/', views.update_expense, name='update_expense'),
    path('expense/delete/<int:pk>/', views.delete_expense, name='delete_expense'),

    path('inc_exp_reports', views.inc_exp_reports, name='inc_exp_reports'),
path('income/', views.income_page, name='income_page'),
path('expense/', views.expense_page, name='expense_page'),




  path('product-sales-summary/', views.product_sales_summary, name='product_sales_summary'),



    path('employee/product-assign/', views.employee_product_assign, name='employee_product_assign'),
    path('api_checkout', views.api_checkout, name='api_checkout'),
    path('employee_order_list/', views.employee_order_list, name='employee_order_list'),
    path('employee_order_detail/<int:order_id>/', views.employee_order_detail, name='employee_order_detail'),
    
    # --- ADD THIS LINE BELOW ---
    path('canteen/order-detail/<int:order_id>/', views.canteen_order_detail_api, name='canteen_order_detail_api'),
    # ---------------------------
    path('employee_order_delete/<int:order_id>/', views.employee_order_delete, name='employee_order_delete'),
    
    path('canteen/orders/', views.order_from_canteen, name='order_from_canteen'),

    path('repay_credit_amount', views.repay_credit_amount, name='repay_credit_amount'),



        path("supplier_product_assign", views.supplier_product_assign, name="supplier_product_assign"),
    path("api_checkoutt", views.api_checkoutt, name="api_checkoutt"),
 path('api/sync-order/', SyncOrderView.as_view()),
]




