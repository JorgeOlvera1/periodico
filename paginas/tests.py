from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class PruebasPaginaInicio(TestCase):
    def test_inicio_sin_sesion(self):
        respuesta = self.client.get(reverse("inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "inicio.html")
        self.assertContains(respuesta, "Iniciar sesión")
        self.assertContains(respuesta, "Registrarse")

    def test_inicio_con_sesion_y_edad(self):
        Usuario = get_user_model()
        usuario = Usuario.objects.create_user(
            username="maria",
            email="maria@ejemplo.mx",
            password="Clave-segura-2026",
            edad=20,
        )
        self.client.force_login(usuario)
        respuesta = self.client.get(reverse("inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Hola, maria (20 años)")
        self.assertContains(respuesta, "Cerrar sesión")

    def test_inicio_con_sesion_sin_edad(self):
        Usuario = get_user_model()
        usuario = Usuario.objects.create_user(
            username="luis",
            email="luis@ejemplo.mx",
            password="Clave-segura-2026",
        )
        self.client.force_login(usuario)
        respuesta = self.client.get(reverse("inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Hola, luis")
        self.assertNotContains(respuesta, "años)")
