import logging
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.admin_panel.models import Doctor, Service
from apps.patients.models import Appointment
from .models import ChatLog
from .utils import rule_based_answer, build_gemini_prompt, detect_language

logger = logging.getLogger(__name__)


def _get_context(user):
    doctors = list(Doctor.objects.filter(is_available=True).values(
        'name', 'specialization', 'qualifications', 'experience_years', 'rating', 'consultation_fee'))
    services = list(Service.objects.values('name', 'price', 'description'))
    pending = None
    user_context = "Guest user."
    if user and user.is_authenticated and hasattr(user, 'patient_profile'):
        pending = Appointment.objects.filter(patient=user.patient_profile, status='pending').count()
        user_context = f"User has {pending} pending appointments."
    return doctors, services, pending, user_context


def _call_with_timeout(func, timeout=7):
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
        fut = ex.submit(func)
        try:
            return fut.result(timeout=timeout)
        except concurrent.futures.TimeoutError:
            logger.warning("Gemini call timed out after %ss", timeout)
            return None
        except Exception as e:
            raise e


def _gemini_answer(prompt):
    if not settings.GEMINI_API_KEY:
        return None

    def _try_new_sdk():
        from google import genai as new_genai
        client = new_genai.Client(api_key=settings.GEMINI_API_KEY, http_options={'timeout': 4000})
        for model_name in ['gemini-flash-latest', 'gemini-3.5-flash']:
            try:
                resp = client.models.generate_content(model=model_name, contents=prompt)
                text = getattr(resp, 'text', None)
                if text:
                    return text
            except Exception as e:
                logger.warning(f"genai {model_name} failed: {e}")
                continue
        return None

    def _try_old_sdk():
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        for model_name in ['gemini-flash-latest']:
            try:
                model = genai.GenerativeModel(model_name)
                resp = model.generate_content(prompt, request_options={'timeout': 4})
                text = getattr(resp, 'text', None)
                if text:
                    return text
            except Exception as inner:
                logger.warning(f"generativeai {model_name} failed: {inner}")
                continue
        return None

    # timeout each SDK attempt (fast fallback to rule_based)
    try:
        ans = _call_with_timeout(_try_new_sdk, timeout=5)
        if ans:
            return ans
    except Exception as e:
        logger.warning(f"new genai SDK error: {e}")
    try:
        ans = _call_with_timeout(_try_old_sdk, timeout=5)
        if ans:
            return ans
    except Exception as e:
        logger.warning(f"Gemini failed, fallback: {e}")
    return None


@api_view(['POST'])
@permission_classes([AllowAny])
def chatbot_response(request):
    user_query = request.data.get('message') or request.POST.get('message') or ''
    history = request.data.get('history') or []
    if not user_query.strip():
        return Response({'response': 'Please type a question about doctors, appointments or emergency.'})
    doctors, services, pending, user_context = _get_context(request.user)
    # include recent history in prompt context (last 4 turns)
    hist_txt = ""
    if history:
        try:
            pairs = history[-6:]
            hist_txt = "\nRecent conversation:\n" + "\n".join([f"{h.get('role','user')}: {h.get('content','')[:200]}" for h in pairs])
        except: pass
    prompt = build_gemini_prompt(doctors, services, user_context, user_query) + hist_txt
    answer = _gemini_answer(prompt)
    if not answer:
        answer = rule_based_answer(user_query, doctors, services, pending)
    try:
        ChatLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            message=user_query[:1000], response=answer[:2000])
    except Exception:
        pass
    return Response({'response': answer, 'lang': detect_language(user_query)})


@csrf_exempt
@require_POST
def chatbot_response_legacy(request):
    """Legacy form-post endpoint for simple fetch() without DRF."""
    msg = request.POST.get('message', '')
    doctors, services, pending, user_context = _get_context(request.user)
    answer = _gemini_answer(build_gemini_prompt(doctors, services, user_context, msg))
    if not answer:
        answer = rule_based_answer(msg, doctors, services, pending)
    return JsonResponse({'response': answer})
