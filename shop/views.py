from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.conf import settings
from django.utils import translation
from .models import Category, Product, Order, OrderItem
from .forms import OrderCreateForm, ProductForm
from .cart import Cart


def is_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


def home(request):
    """Home page with usage instructions"""
    return render(request, 'shop/home.html')


def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(available=True)
    search_query = request.GET.get('search', '')

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) | Q(description__icontains=search_query)
        )

    # Pagination: 3 items per page
    paginator = Paginator(products, 3)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    return render(request, 'shop/product_list.html', {
        'category': category,
        'categories': categories,
        'products': page_obj,
        'search_query': search_query,
    })


def product_detail(request, id, slug):
    product = get_object_or_404(Product, id=id, slug=slug, available=True)
    return render(request, 'shop/product_detail.html', {'product': product})


def cart_detail(request):
    cart = Cart(request)
    return render(request, 'shop/cart.html', {'cart': cart})


def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))
    cart.add(product=product, quantity=quantity, override_quantity=False)
    return redirect('cart_detail')


def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.remove(product)
    return redirect('cart_detail')


@login_required
def order_create(request):
    cart = Cart(request)
    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            # ตรวจสอบว่าลูกค้ายืนยันการชำระเงินแล้วหรือไม่
            payment_confirmed = form.cleaned_data.get('payment_confirmed', False)
            if not payment_confirmed:
                messages.error(request, 'กรุณายืนยันว่าชำระเงินแล้วก่อนสั่งซื้อ โปรดสแกน QR Code และชำระเงินก่อนกด Place Order')
                return render(request, 'shop/checkout.html', {'cart': cart, 'form': form})
            
            order = form.save(commit=False)
            order.user = request.user
            order.save()
            for item in cart:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    price=item['price'],
                    quantity=item['quantity']
                )
            cart.clear()
            messages.success(request, 'สั่งซื้อสำเร็จ! กรุณาชำระเงินตาม QR Code ที่แสดง')
            return redirect('order_success', order_id=order.id)
        else:
            # ถ้า form ไม่ valid อาจเกิดจากการไม่เช็ค payment_confirmed
            if 'payment_confirmed' in form.errors:
                messages.error(request, 'กรุณายืนยันว่าชำระเงินแล้วก่อนสั่งซื้อ')
    else:
        form = OrderCreateForm()
    return render(request, 'shop/checkout.html', {'cart': cart, 'form': form})


@login_required
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'shop/order_success.html', {'order': order})


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user)
    return render(request, 'shop/order_list.html', {'orders': orders})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'shop/order_detail.html', {'order': order})


def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}!')
            return redirect('login')
    else:
        form = UserCreationForm()
    return render(request, 'shop/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('product_list')
            else:
                messages.error(request, "Invalid username or password.")
        else:
            messages.error(request, "Invalid username or password.")
    form = AuthenticationForm()
    return render(request, 'shop/login.html', {'form': form})


def logout_view(request):
    auth_logout(request)
    messages.info(request, "You have been successfully logged out.")
    return redirect('home')


def switch_language(request, lang_code):
    available_languages = dict(settings.LANGUAGES)
    if lang_code not in available_languages:
        messages.error(request, "Language not supported.")
        return redirect('home')

    translation.activate(lang_code)
    request.session[translation.LANGUAGE_SESSION_KEY] = lang_code

    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER') or 'home'
    response = redirect(next_url)
    response.set_cookie(settings.LANGUAGE_COOKIE_NAME, lang_code)
    return response


@login_required
@user_passes_test(is_admin)
def product_add(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Product "{product.name}" has been added successfully!')
            return redirect('product_detail', id=product.id, slug=product.slug)
    else:
        form = ProductForm()
    return render(request, 'shop/product_form.html', {'form': form, 'action': 'Add'})


@login_required
@user_passes_test(is_admin)
def product_edit(request, id):
    product = get_object_or_404(Product, id=id)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Product "{product.name}" has been updated successfully!')
            return redirect('product_detail', id=product.id, slug=product.slug)
    else:
        form = ProductForm(instance=product)
    return render(request, 'shop/product_form.html', {'form': form, 'product': product, 'action': 'Edit'})


@login_required
@user_passes_test(is_admin)
def product_delete(request, id):
    product = get_object_or_404(Product, id=id)
    if request.method == 'POST':
        product_name = product.name
        product.delete()
        messages.success(request, f'Product "{product_name}" has been deleted successfully!')
        return redirect('product_list')
    return render(request, 'shop/product_delete.html', {'product': product})


@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    products = Product.objects.all().order_by('-created_at')
    categories = Category.objects.all()
    products_count = products.count()
    available_count = products.filter(available=True).count()
    return render(request, 'shop/admin_dashboard.html', {
        'products': products,
        'categories': categories,
        'products_count': products_count,
        'available_count': available_count,
    })

