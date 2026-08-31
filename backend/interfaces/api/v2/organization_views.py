from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

from application.commands.organizations import (
    create_company, create_room, create_store,
    delete_company, delete_room, delete_store,
    update_company, update_room, update_store,
)
from application.queries.v2_organizations import (
    visible_companies,
    visible_rooms,
    visible_stores,
)
from interfaces.api.auth.views import ApplicationAPIView

from .organization_serializers import (
    V2CompanyCreateSerializer,
    V2CompanyListSerializer,
    V2CompanySerializer,
    V2CompanyUpdateSerializer,
    serialize_company,
    V2RoomListSerializer,
    V2RoomSerializer,
    V2RoomWriteSerializer,
    V2RoomUpdateSerializer,
    V2StoreListSerializer,
    V2StoreSerializer,
    V2StoreWriteSerializer,
    V2StoreUpdateSerializer,
    serialize_room,
    serialize_store,
)
from .authentication import TenantJWTAuthentication
from .pagination import PAGE_PARAMETER


class V2CompanyCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_companies_list", parameters=[PAGE_PARAMETER], responses={200: V2CompanyListSerializer})
    def get(self, request):
        companies = visible_companies(request.user).order_by("id")
        return self.paginated_response(request, companies, serialize_company)

    @extend_schema(operation_id="v2_companies_create", request=V2CompanyCreateSerializer, responses={201: V2CompanySerializer})
    def post(self, request):
        data = self.validate(V2CompanyCreateSerializer(data=request.data))
        company = create_company(actor_account_id=request.user.id, **data)
        return Response(serialize_company(company), status=201)


class V2CompanyDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_companies_retrieve", responses={200: V2CompanySerializer})
    def get(self, request, company_id: int):
        company = visible_companies(request.user).filter(id=company_id).first()
        if company is None:
            raise NotFound()
        return Response(serialize_company(company))

    @extend_schema(operation_id="v2_companies_update", request=V2CompanyUpdateSerializer, responses={200: V2CompanySerializer})
    def patch(self, request, company_id: int):
        company = visible_companies(request.user).filter(id=company_id).first()
        if company is None:
            raise NotFound()
        data = self.validate(V2CompanyUpdateSerializer(data=request.data, partial=True))
        company = update_company(actor_account_id=request.user.id, company_id=company_id, values=data)
        return Response(serialize_company(company))

    @extend_schema(operation_id="v2_companies_destroy", request=None, responses={204: None})
    def delete(self, request, company_id: int):
        company = visible_companies(request.user).filter(id=company_id).first()
        if company is None:
            raise NotFound()
        delete_company(actor_account_id=request.user.id, company_id=company_id)
        return Response(status=204)


class V2StoreCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_stores_list", parameters=[PAGE_PARAMETER], responses={200: V2StoreListSerializer})
    def get(self, request):
        stores = visible_stores(request.user).order_by("id")
        return self.paginated_response(request, stores, serialize_store)

    @extend_schema(operation_id="v2_stores_create", request=V2StoreWriteSerializer, responses={201: V2StoreSerializer})
    def post(self, request):
        data = self.validate(V2StoreWriteSerializer(data=request.data))
        store = create_store(actor_account_id=request.user.id, **data)
        return Response(serialize_store(store), status=201)


class V2StoreDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_stores_retrieve", responses={200: V2StoreSerializer})
    def get(self, request, store_id: int):
        store = visible_stores(request.user).filter(id=store_id).first()
        if store is None:
            raise NotFound()
        return Response(serialize_store(store))

    @extend_schema(operation_id="v2_stores_update", request=V2StoreUpdateSerializer, responses={200: V2StoreSerializer})
    def patch(self, request, store_id: int):
        store = visible_stores(request.user).filter(id=store_id).first()
        if store is None:
            raise NotFound()
        data = self.validate(V2StoreUpdateSerializer(data=request.data, partial=True))
        store = update_store(actor_account_id=request.user.id, store_id=store_id, values=data)
        return Response(serialize_store(store))

    @extend_schema(operation_id="v2_stores_destroy", request=None, responses={204: None})
    def delete(self, request, store_id: int):
        store = visible_stores(request.user).filter(id=store_id).first()
        if store is None:
            raise NotFound()
        delete_store(actor_account_id=request.user.id, store_id=store_id)
        return Response(status=204)


class V2RoomCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_rooms_list", parameters=[PAGE_PARAMETER], responses={200: V2RoomListSerializer})
    def get(self, request):
        rooms = visible_rooms(request.user).order_by("id")
        return self.paginated_response(request, rooms, serialize_room)

    @extend_schema(operation_id="v2_rooms_create", request=V2RoomWriteSerializer, responses={201: V2RoomSerializer})
    def post(self, request):
        data = self.validate(V2RoomWriteSerializer(data=request.data))
        room = create_room(actor_account_id=request.user.id, **data)
        return Response(serialize_room(room), status=201)


class V2RoomDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_rooms_retrieve", responses={200: V2RoomSerializer})
    def get(self, request, room_id: int):
        room = visible_rooms(request.user).filter(id=room_id).first()
        if room is None:
            raise NotFound()
        return Response(serialize_room(room))

    @extend_schema(operation_id="v2_rooms_update", request=V2RoomUpdateSerializer, responses={200: V2RoomSerializer})
    def patch(self, request, room_id: int):
        room = visible_rooms(request.user).filter(id=room_id).first()
        if room is None:
            raise NotFound()
        data = self.validate(V2RoomUpdateSerializer(data=request.data, partial=True))
        room = update_room(actor_account_id=request.user.id, room_id=room_id, values=data)
        return Response(serialize_room(room))

    @extend_schema(operation_id="v2_rooms_destroy", request=None, responses={204: None})
    def delete(self, request, room_id: int):
        room = visible_rooms(request.user).filter(id=room_id).first()
        if room is None:
            raise NotFound()
        delete_room(actor_account_id=request.user.id, room_id=room_id)
        return Response(status=204)
