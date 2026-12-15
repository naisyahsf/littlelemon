# from django.shortcuts import render

# Create your views here.
import datetime
import json
from django.core import serializers
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from .models import Booking


def book(request):
    today = datetime.date.today().isoformat()
    bookings_today = Booking.objects.filter(reservation_date=today).order_by('reservation_slot')
    booked_slots = list(bookings_today.values_list('reservation_slot', flat=True))
    time_slots = list(range(10, 21))  # 10 AM hingga 8 PM (10..20)
    return render(
        request,
        'book.html',
        {
            'today': today,
            'bookings': bookings_today,
            'booked_slots': booked_slots,
            'time_slots': time_slots,
        },
    )


def reservations(request):
    date_str = request.GET.get('date')
    if date_str:
        qs = Booking.objects.filter(reservation_date=date_str).order_by('reservation_slot')
    else:
        qs = Booking.objects.all().order_by('reservation_date', 'reservation_slot')

    booking_json = serializers.serialize('json', qs)
    return render(
        request,
        'reservations.html',
        {
            'bookings': booking_json,
            'selected_date': date_str or '',
        },
    )


@csrf_exempt
def bookings(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)

        first_name = (data.get('first_name') or '').strip()
        reservation_date = data.get('reservation_date')
        reservation_slot = data.get('reservation_slot')

        if not first_name or not reservation_date or reservation_slot is None:
            return JsonResponse({'error': 'All fields are required.'}, status=400)

        try:
            slot_int = int(reservation_slot)
            parsed_date = datetime.date.fromisoformat(str(reservation_date))
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Invalid date or slot.'}, status=400)

        # Halang tempahan berganda pada tarikh dan slot yang sama
        if Booking.objects.filter(reservation_date=parsed_date, reservation_slot=slot_int).exists():
            return JsonResponse(
                {'error': 'This time slot is already booked for the selected date.'},
                status=409,
            )

        booking = Booking.objects.create(
            first_name=first_name,
            reservation_date=parsed_date,
            reservation_slot=slot_int,
        )
        booking_json = serializers.serialize('json', [booking])
        return HttpResponse(booking_json, content_type='application/json', status=201)

    # GET: pulangkan JSON mengikut ?date=YYYY-MM-DD jika ada, atau semua tempahan
    date_str = request.GET.get('date')
    if date_str:
        try:
            parsed_date = datetime.date.fromisoformat(date_str)
        except ValueError:
            return HttpResponse('[]', content_type='application/json')
        qs = Booking.objects.filter(reservation_date=parsed_date).order_by('reservation_slot')
    else:
        qs = Booking.objects.all().order_by('reservation_date', 'reservation_slot')

    booking_json = serializers.serialize('json', qs)
    return HttpResponse(booking_json, content_type='application/json')