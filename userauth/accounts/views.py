from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.conf import settings
from .models import Person
import uuid

# Temporary dict to hold tokens before verification
pending_verifications = {}

def signup(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        password = request.POST.get("password")

        if Person.objects.filter(email=email).exists():
            return render(request, "signup.html", {"error": "Email already exists"})

        user = Person.objects.create(name=name, email=email, password=password)
        token = str(uuid.uuid4())
        pending_verifications[token] = user.id  

        # send confirmation email
        link = request.build_absolute_uri(f"/verify/{token}/")
        send_mail(
            "Confirm your account",
            f"Hi {name}, please confirm your account by clicking this link: {link}",
            settings.EMAIL_HOST_USER,
            [email],
            fail_silently=False,
        )

        # Show waiting page
        return render(request, "waiting.html")

    return render(request, "signup.html")


def verify_email(request, token):
    user_id = pending_verifications.get(token)
    if user_id:
        user = Person.objects.get(id=user_id)
        user.is_verified = True
        user.save()
        del pending_verifications[token]
        return redirect("login")
    return render(request, "verification_failed.html")

def login(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")

        try:
            user = Person.objects.get(email=email)
            if not user.is_verified:
                return render(request, "login.html", {"error": "Please verify your email first."})

            if user.password == password:
                request.session["user_id"] = user.id
                return redirect("dashboard")
            else:
                return render(request, "login.html", {"error": "Invalid password"})
        except Person.DoesNotExist:
            return render(request, "login.html", {"error": "User not found"})

    return render(request, "login.html")

def dashboard(request):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    user = Person.objects.get(id=user_id)
    return render(request, "dashboard.html", {"user": user})
