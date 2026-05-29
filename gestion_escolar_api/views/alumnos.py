from django.db import transaction
from rest_framework import permissions
from rest_framework import generics
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth.models import Group, User
from django.shortcuts import get_object_or_404
from gestion_escolar_api.models import Alumnos
from gestion_escolar_api.serializers import UserSerializer, AlumnoSerializer

class AlumnosView(generics.CreateAPIView):
    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return [] 
    
    # ==========================================
    # --- AQUÍ ESTÁ EL NUEVO MÉTODO GET ---
    # ==========================================
    def get(self, request, *args, **kwargs):
        alumno_id = request.GET.get("id")
        if not alumno_id:
            return Response({"error": "ID no proporcionado"}, status=status.HTTP_400_BAD_REQUEST)
        
        alumno = get_object_or_404(Alumnos, id=alumno_id)
        serializer = AlumnoSerializer(alumno)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        user_serializer = UserSerializer(data=request.data)
        
        if user_serializer.is_valid():
            # Como este es el registro de alumnos, le asignamos el rol automáticamente
            # Asegúrate de que coincida con mayúsculas/minúsculas de tu base de datos (ej. 'alumno' o 'Alumno')
            role = 'alumno' 

            first_name = request.data['first_name']
            last_name = request.data['last_name']
            email = request.data['email']
            password = request.data['password']
            
            existing_user = User.objects.filter(email=email).first()
            if existing_user:
                return Response({"message": "Username " + email + ", is already taken"}, status=status.HTTP_400_BAD_REQUEST)

            # Creamos al usuario en la tabla auth_user de Django
            user = User.objects.create(
                username=email,
                email=email,
                first_name=first_name,
                last_name=last_name,
                is_active=1
            )
            user.set_password(password)
            user.save()

            # Lo asignamos al grupo de 'alumno'
            group, created = Group.objects.get_or_create(name=role)
            group.user_set.add(user)

            # Creamos el registro en la tabla específica de Alumnos
            alumno = Alumnos.objects.create(
                user=user,
                matricula=request.data["matricula"],
                fecha_nacimiento=request.data["fecha_nacimiento"],
                telefono=request.data["telefono"],
                carrera=request.data["carrera"],
                materias_array=request.data["materias_array"]
            )

            return Response({"Alumno creado con ID": alumno.id }, status=status.HTTP_201_CREATED)

        return Response(user_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    @transaction.atomic
    def put(self, request, *args, **kwargs):
        # Obtenemos el ID del alumno que viene en el JSON
        alumno_id = request.data.get("id")
        alumno = get_object_or_404(Alumnos, id=alumno_id)
        user = alumno.user

        try:
            # Actualizamos los datos del User (Django Auth)
            user.first_name = request.data.get("first_name", user.first_name)
            user.last_name = request.data.get("last_name", user.last_name)
            
            # Si se envía un password nuevo, lo actualizamos
            password = request.data.get("password")
            if password:
                user.set_password(password)
            user.save()

            # Actualizamos los datos específicos del Alumno
            alumno.matricula = request.data.get("matricula", alumno.matricula)
            alumno.fecha_nacimiento = request.data.get("fecha_nacimiento", alumno.fecha_nacimiento)
            alumno.telefono = request.data.get("telefono", alumno.telefono)
            alumno.carrera = request.data.get("carrera", alumno.carrera)
            alumno.materias_array = request.data.get("materias_array", alumno.materias_array)
            alumno.save()

            return Response({"details": "Alumno actualizado correctamente"}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, *args, **kwargs):
        alumno_id = request.GET.get("id") or request.data.get("id")
        alumno = get_object_or_404(Alumnos, id=alumno_id)
        try:
            alumno.user.delete()
            return Response({"details": "Alumno eliminado"}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"details": "Error al eliminar alumno"}, status=status.HTTP_400_BAD_REQUEST)

class AlumnosAll(APIView):
    def get(self, request, *args, **kwargs):
        alumnos = Alumnos.objects.all()
        serializer = AlumnoSerializer(alumnos, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class TotalMaterias(APIView):
    """
    Endpoint que devuelve el total de alumnos inscritos en cada materia
    """
    def get(self, request):
        try:
            materias_disponibles = [
                "Aplicaciones Web",
                "Programación 1",
                "Bases de datos",
                "Tecnologías Web",
                "Minería de datos",
                "Desarrollo móvil",
                "Estructuras de datos",
                "Administración de redes",
                "Ingeniería de Software",
                "Administración de S.O."
            ]
            
            # Inicializar contador para cada materia
            materias_inscritas = {materia: 0 for materia in materias_disponibles}
            
            # Contar alumnos por materia
            for alumno in Alumnos.objects.all():
                if alumno.materias_array:
                    # Si materias_array es un list o array JSON
                    if isinstance(alumno.materias_array, list):
                        for materia in alumno.materias_array:
                            if materia in materias_inscritas:
                                materias_inscritas[materia] += 1
            
            return Response(materias_inscritas, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"error": str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )