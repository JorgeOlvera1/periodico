import re
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse


class PruebasUsuarioPersonalizado(TestCase):
    def test_crear_usuario(self):
        Usuario = get_user_model()
        usuario = Usuario.objects.create_user(
            username="ana",
            email="ana@ejemplo.mx",
            password="Clave-segura-2026",
            edad=20,
        )
        self.assertEqual(usuario.username, "ana")
        self.assertEqual(usuario.email, "ana@ejemplo.mx")
        self.assertEqual(usuario.edad, 20)
        self.assertTrue(usuario.is_active)
        self.assertFalse(usuario.is_staff)
        self.assertFalse(usuario.is_superuser)

    def test_crear_usuario_sin_edad(self):
        Usuario = get_user_model()
        usuario = Usuario.objects.create_user(
            username="luis",
            email="luis@ejemplo.mx",
            password="Clave-segura-2026",
        )
        self.assertIsNone(usuario.edad)

    def test_crear_superusuario(self):
        Usuario = get_user_model()
        admin = Usuario.objects.create_superuser(
            username="jefa",
            email="jefa@ejemplo.mx",
            password="Clave-segura-2026",
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)


class PruebasRegistro(TestCase):
    def test_pagina_registro(self):
        respuesta = self.client.get(reverse("registro"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "registration/registro.html")
        self.assertContains(respuesta, "bootstrap.min.css")
        self.assertContains(respuesta, "form-control")

    def test_registro_crea_usuario_personalizado(self):
        respuesta = self.client.post(
            reverse("registro"),
            {
                "username": "maria",
                "email": "maria@ejemplo.mx",
                "edad": "19",
                "password1": "Clave-segura-2026",
                "password2": "Clave-segura-2026",
            },
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertRedirects(respuesta, reverse("login"))
        Usuario = get_user_model()
        usuario = Usuario.objects.get(username="maria")
        self.assertEqual(usuario.email, "maria@ejemplo.mx")
        self.assertEqual(usuario.edad, 19)

    def test_registro_contrasenas_distintas(self):
        respuesta = self.client.post(
            reverse("registro"),
            {
                "username": "pedro",
                "email": "pedro@ejemplo.mx",
                "edad": "22",
                "password1": "Clave-segura-2026",
                "password2": "Otra-clave-distinta",
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        Usuario = get_user_model()
        self.assertFalse(Usuario.objects.filter(username="pedro").exists())


class PruebasReinicioContrasena(TestCase):
    def setUp(self):
        Usuario = get_user_model()
        self.usuario = Usuario.objects.create_user(
            username="maria",
            email="maria@ejemplo.mx",
            password="Clave-anterior-2026",
            edad=20,
        )

    def test_flujo_completo_reinicio_contrasena(self):
        # 1. Solicitar reinicio
        respuesta = self.client.post(
            reverse("password_reset"),
            {"email": "maria@ejemplo.mx"},
        )
        self.assertRedirects(respuesta, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)

        # 2. Extraer enlace del correo enviado (Reto Tema 2.16)
        cuerpo = mail.outbox[0].body
        coincidencia = re.search(r"(/cuentas/reset/[^\s]+)", cuerpo)
        self.assertIsNotNone(coincidencia)
        url_reinicio = coincidencia.group(1)

        # 3. Abrir el enlace y establecer nueva contraseña
        respuesta_enlace = self.client.get(url_reinicio, follow=True)
        self.assertEqual(respuesta_enlace.status_code, 200)
        url_formulario = respuesta_enlace.request["PATH_INFO"]

        respuesta_cambio = self.client.post(
            url_formulario,
            {
                "new_password1": "Clave-nueva-2026",
                "new_password2": "Clave-nueva-2026",
            },
        )
        self.assertRedirects(respuesta_cambio, reverse("password_reset_complete"))

        # 4. Verificar inicio de sesión con la nueva contraseña
        self.assertTrue(
            self.client.login(username="maria", password="Clave-nueva-2026")
        )
