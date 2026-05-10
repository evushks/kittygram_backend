from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from .models import Achievement, Cat, Event, EventRegistration
from .serializers import (AchievementSerializer, CatSerializer,
                           EventSerializer, EventRegistrationSerializer)


class CatViewSet(viewsets.ModelViewSet):
    queryset = Cat.objects.all()
    serializer_class = CatSerializer
    pagination_class = PageNumberPagination

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class AchievementViewSet(viewsets.ModelViewSet):
    queryset = Achievement.objects.all()
    serializer_class = AchievementSerializer
    pagination_class = None


class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.all().order_by('date')
    serializer_class = EventSerializer
    pagination_class = PageNumberPagination

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    @action(detail=True, methods=['post', 'delete'])
    def register(self, request, pk=None):
        event = self.get_object()
        if request.method == 'POST':
            _, created = EventRegistration.objects.get_or_create(
                user=request.user, event=event
            )
            if not created:
                return Response(
                    {'detail': 'Вы уже записаны на это событие.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            return Response(
                {'detail': 'Вы записаны!',
                 'participants_count': event.registrations.count()},
                status=status.HTTP_201_CREATED
            )
        deleted, _ = EventRegistration.objects.filter(
            user=request.user, event=event
        ).delete()
        if not deleted:
            return Response(
                {'detail': 'Вы не были записаны.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        return Response(
            {'detail': 'Регистрация отменена.',
             'participants_count': event.registrations.count()},
            status=status.HTTP_204_NO_CONTENT
        )

    @action(detail=True, methods=['get'], url_path='participants')
    def participants(self, request, pk=None):
        event = self.get_object()
        registrations = event.registrations.select_related('user')
        serializer = EventRegistrationSerializer(registrations, many=True)
        return Response(serializer.data)
