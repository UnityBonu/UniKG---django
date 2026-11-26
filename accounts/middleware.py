from django.contrib.auth.models import User


class ActingUserMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.acting_user = request.user
        if request.user.is_authenticated:
            client_id = request.session.get("acting_as")
            if client_id:
                client = User.objects.filter(pk=client_id, profile__managed_by_id=request.user.pk).first()
                if client:
                    request.acting_user = client
                else:
                    request.session.pop("acting_as", None)
        return self.get_response(request)
