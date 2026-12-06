from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Articulo, Comentario


class PruebasArticulos(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.autora = Usuario.objects.create_user(
            username="autora",
            email="autora@ejemplo.mx",
            password="Clave-segura-2026",
        )
        cls.otro = Usuario.objects.create_user(
            username="otro",
            email="otro@ejemplo.mx",
            password="Clave-segura-2026",
        )
        cls.articulo = Articulo.objects.create(
            titulo="Un buen título",
            cuerpo="Texto del artículo.",
            autor=cls.autora,
        )

    def test_modelo(self):
        self.assertEqual(str(self.articulo), "Un buen título")
        self.assertEqual(
            self.articulo.get_absolute_url(), f"/articulos/{self.articulo.pk}/"
        )

    def test_lista_publica_y_conteo_comentarios(self):
        respuesta = self.client.get(reverse("articulo_lista"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "articulos/lista.html")
        self.assertContains(respuesta, "Un buen título")
        self.assertContains(respuesta, "0 comentarios")

    def test_detalle_publico(self):
        respuesta = self.client.get(self.articulo.get_absolute_url())
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Texto del artículo.")
        self.assertNotContains(respuesta, "Editar")

    def test_crear_requiere_sesion(self):
        respuesta = self.client.get(reverse("articulo_nuevo"))
        self.assertRedirects(
            respuesta, f"{reverse('login')}?next={reverse('articulo_nuevo')}"
        )

    def test_crear_asigna_autor(self):
        self.client.force_login(self.otro)
        respuesta = self.client.post(
            reverse("articulo_nuevo"), {"titulo": "Nuevo", "cuerpo": "Hola."}
        )
        nuevo = Articulo.objects.get(titulo="Nuevo")
        self.assertRedirects(respuesta, nuevo.get_absolute_url())
        self.assertEqual(nuevo.autor, self.otro)

    def test_autor_puede_editar(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(
            reverse("articulo_editar", args=[self.articulo.pk]),
            {"titulo": "Título corregido", "cuerpo": "Texto del artículo."},
        )
        self.assertRedirects(respuesta, self.articulo.get_absolute_url())
        self.articulo.refresh_from_db()
        self.assertEqual(self.articulo.titulo, "Título corregido")

    def test_otro_usuario_no_puede_editar(self):
        self.client.force_login(self.otro)
        respuesta = self.client.get(reverse("articulo_editar", args=[self.articulo.pk]))
        self.assertEqual(respuesta.status_code, 403)
        self.assertTemplateUsed(respuesta, "403.html")

    def test_otro_usuario_no_puede_eliminar(self):
        self.client.force_login(self.otro)
        respuesta = self.client.post(
            reverse("articulo_eliminar", args=[self.articulo.pk])
        )
        self.assertEqual(respuesta.status_code, 403)
        self.assertTrue(Articulo.objects.filter(pk=self.articulo.pk).exists())

    def test_autor_puede_eliminar(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(
            reverse("articulo_eliminar", args=[self.articulo.pk])
        )
        self.assertRedirects(respuesta, reverse("articulo_lista"))
        self.assertFalse(Articulo.objects.filter(pk=self.articulo.pk).exists())

    def test_mis_articulos_requiere_sesion(self):
        respuesta = self.client.get(reverse("mis_articulos"))
        self.assertRedirects(
            respuesta, f"{reverse('login')}?next={reverse('mis_articulos')}"
        )

    def test_mis_articulos_filtra_por_autor(self):
        Articulo.objects.create(
            titulo="Artículo de otro",
            cuerpo="Contenido ajeno.",
            autor=self.otro,
        )
        self.client.force_login(self.autora)
        respuesta = self.client.get(reverse("mis_articulos"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "articulos/mis_articulos.html")
        self.assertContains(respuesta, "Un buen título")
        self.assertNotContains(respuesta, "Artículo de otro")


class PruebasComentarios(TestCase):
    @classmethod
    def setUpTestData(cls):
        Usuario = get_user_model()
        cls.autora = Usuario.objects.create_user(
            username="autora",
            email="autora@ejemplo.mx",
            password="Clave-segura-2026",
        )
        cls.lector = Usuario.objects.create_user(
            username="lector",
            email="lector@ejemplo.mx",
            password="Clave-segura-2026",
        )
        cls.articulo = Articulo.objects.create(
            titulo="Un buen título",
            cuerpo="Texto del artículo.",
            autor=cls.autora,
        )
        cls.comentario = Comentario.objects.create(
            articulo=cls.articulo,
            comentario="Muy interesante.",
            autor=cls.lector,
        )
        cls.url_comentar = reverse("articulo_comentar", args=[cls.articulo.pk])

    def test_modelo(self):
        self.assertEqual(str(self.comentario), "Muy interesante.")
        self.assertEqual(self.articulo.comentarios.count(), 1)

    def test_detalle_y_lista_muestran_comentarios(self):
        resp_detalle = self.client.get(self.articulo.get_absolute_url())
        self.assertContains(resp_detalle, "Comentarios (1)")
        self.assertContains(resp_detalle, "Muy interesante.")
        self.assertContains(resp_detalle, "Inicia sesión")

        resp_lista = self.client.get(reverse("articulo_lista"))
        self.assertContains(resp_lista, "1 comentario")

    def test_comentar_requiere_sesion(self):
        respuesta = self.client.post(self.url_comentar, {"comentario": "Hola."})
        self.assertRedirects(respuesta, f"{reverse('login')}?next={self.url_comentar}")
        self.assertEqual(Comentario.objects.count(), 1)

    def test_comentar(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(self.url_comentar, {"comentario": "¡Gracias!"})
        self.assertRedirects(
            respuesta, f"{self.articulo.get_absolute_url()}#comentarios"
        )
        nuevo = Comentario.objects.get(comentario="¡Gracias!")
        self.assertEqual(nuevo.autor, self.autora)
        self.assertEqual(nuevo.articulo, self.articulo)

    def test_comentario_vacio(self):
        self.client.force_login(self.autora)
        respuesta = self.client.post(self.url_comentar, {"comentario": ""})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Este campo es obligatorio")
        self.assertEqual(Comentario.objects.count(), 1)

    def test_comentar_solo_por_post(self):
        self.client.force_login(self.autora)
        respuesta = self.client.get(self.url_comentar)
        self.assertEqual(respuesta.status_code, 405)

    def test_autor_comentario_puede_eliminarlo(self):
        self.client.force_login(self.lector)
        url_eliminar = reverse("comentario_eliminar", args=[self.comentario.pk])
        respuesta = self.client.post(url_eliminar)
        self.assertRedirects(
            respuesta, f"{self.articulo.get_absolute_url()}#comentarios"
        )
        self.assertFalse(Comentario.objects.filter(pk=self.comentario.pk).exists())

    def test_otro_usuario_no_puede_eliminar_comentario(self):
        self.client.force_login(self.autora)
        url_eliminar = reverse("comentario_eliminar", args=[self.comentario.pk])
        respuesta = self.client.post(url_eliminar)
        self.assertEqual(respuesta.status_code, 403)
        self.assertTrue(Comentario.objects.filter(pk=self.comentario.pk).exists())

    def test_eliminar_comentario_requiere_sesion(self):
        url_eliminar = reverse("comentario_eliminar", args=[self.comentario.pk])
        respuesta = self.client.post(url_eliminar)
        self.assertRedirects(respuesta, f"{reverse('login')}?next={url_eliminar}")
        self.assertTrue(Comentario.objects.filter(pk=self.comentario.pk).exists())
