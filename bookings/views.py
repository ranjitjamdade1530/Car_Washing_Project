# bookings/views.py
from django.shortcuts import render, get_object_or_404, redirect
from .models import Service, Booking
from .forms import BookingForm
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login as auth_login

from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from datetime import time
OPENING_TIME = time(10, 0)   # 10:00 AM
CLOSING_TIME = time(17, 0)   # 5:00 PM
def home(request):
    services = Service.objects.filter(active=True)
    return render(request, 'bookings/home.html', {'services': services})

def service_detail(request, slug):
    service = get_object_or_404(Service, slug=slug, active=True)
    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.warning(request, "Please login to book a service.")
            return redirect('login')
        form = BookingForm(request.POST)
        if form.is_valid():
            scheduled_dt = form.cleaned_data['scheduled_at']
            if timezone.is_naive(scheduled_dt):
                scheduled_dt = timezone.make_aware(scheduled_dt, timezone.get_current_timezone())

            local_dt = timezone.localtime(scheduled_dt)

            if scheduled_dt <= timezone.now():
                form.add_error(None, "You cannot book a past time. Choose a future time.")
            elif not (OPENING_TIME <= local_dt.time() <= CLOSING_TIME):
                form.add_error(None, "Bookings are allowed only between 10:00 AM and 5:00 PM.")
            elif Booking.objects.filter(
                service=service,
                scheduled_at=scheduled_dt
            ).exclude(status=Booking.STATUS_CANCELLED).exists():
                form.add_error(None, "This slot is already booked. Choose another time.")
            else:
                booking = Booking.objects.create(
                    user=request.user,
                    service=service,
                    scheduled_at=scheduled_dt,
                    phone=form.cleaned_data.get('phone', ''),
                    notes=form.cleaned_data.get('notes', '')
                )
                messages.success(
                    request,
                    f"Booking created for {service.name} on {local_dt.strftime('%Y-%m-%d %H:%M')}."
                )
                return redirect('booking_success', booking_id=booking.id)
    else:
        form = BookingForm()
    
    return render(request, 'bookings/service_detail.html', {'service': service, 'form': form})

def booking_success(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    return render(request, 'bookings/booking_success.html', {'booking': booking})

@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-scheduled_at')
    return render(request, 'bookings/my_bookings.html', {'bookings': bookings})
    
@login_required
def download_bookings_pdf(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-scheduled_at')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="my_bookings.pdf"'

    doc = SimpleDocTemplate(response, pagesize=A4)
    styles = getSampleStyleSheet()

    data = [['Service', 'When', 'Status', 'Phone']]
    for b in bookings:
        when = b.scheduled_at
        if timezone.is_aware(when):
            when = timezone.localtime(when)
        data.append([
            b.service.name,
            when.strftime('%Y-%m-%d %H:%M'),
            b.get_status_display(),
            b.phone or '-',
        ])

    if len(data) == 1:
        data.append(['No bookings yet', '', '', ''])

    table = Table(data, colWidths=[180, 120, 90, 100], repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d6efd')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))

    doc.build([Paragraph('My Bookings', styles['Title']), Spacer(1, 12), table])
    return response

@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.status not in [Booking.STATUS_CANCELLED, Booking.STATUS_COMPLETED]:
        booking.status = Booking.STATUS_CANCELLED
        booking.save()
        messages.success(request, "Booking cancelled.")
    return redirect('my_bookings')

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)  # auto-login after registration
            messages.success(request, "Registration successful. You are now logged in.")
            return redirect('home')
    else:
        form = UserCreationForm()
    
    return render(request, 'bookings/register.html', {'form': form})

#gKUE[<@')

def service_list(request):
    services = Service.objects.filter(active=True)
    return render(request, 'bookings/service_list.html', {'services': services})


from django.contrib.auth import logout
from django.shortcuts import redirect

def logout_view(request):
    logout(request)
    return redirect('home')

