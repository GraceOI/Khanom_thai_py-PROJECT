from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('products/category/<slug:category_slug>/', views.product_list, name='product_list_by_category'),
    path('products/<int:id>/<slug:slug>/', views.product_detail, name='product_detail'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('create/', views.order_create, name='order_create'),
    path('order/<int:order_id>/success/', views.order_success, name='order_success'),
    path('orders/', views.order_list, name='order_list'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('lang/<str:lang_code>/', views.switch_language, name='switch_language'),
    # Admin product management
    path('manage/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('manage/product/add/', views.product_add, name='product_add'),
    path('manage/product/<int:id>/edit/', views.product_edit, name='product_edit'),
    path('manage/product/<int:id>/delete/', views.product_delete, name='product_delete'),
]

