# Enviar un tour guiado

[English](CONTRIBUTING.md) · **Español**

> **Importante: enviar un tour no lo publica.** Un bot lo comprueba y después el responsable lo **revisa a mano**. La revisión puede tardar días, te pueden pedir cambios y un tour puede no aceptarse (por ejemplo, si repite uno que ya existe, si los textos no están bien o si no encaja en Offlined). Solo los tours aprobados aparecen en Offlined y en la web.

## 1. Haz el tour

**En Offlined (lo más fácil):**
- *Wiki Flight:* «Tours Guiados» → «Mis tours» → «Nuevo tour». Elige las paradas en el mapa y escribe el título, el resumen y, si quieres, una nota en algunas paradas, en tu idioma. Vuélalo para probarlo.
- *Wiki Submarino:* en Mares y Océanos, «Tours Guiados» → «Mis tours» → «Nuevo tour», y añade pecios que tengan modelo 3D propio.
- Después, «Exportar para compartir»: Offlined traduce tus textos a los otros 9 idiomas con su modelo de IA local, te deja revisarlos y guarda el archivo `.json` en tu carpeta `Exports\Community`. Todo sin conexión: Offlined no se conecta a GitHub ni envía nada. Si quieres compartirlo, lo subes tú desde tu ordenador con el formulario (paso 3).

**A mano o con un asistente de IA:** sigue [kit/FORMAT.md](kit/FORMAT.md) o usa [kit/PROMPT.md](kit/PROMPT.md).

## 2. Compruébalo

Abre el [comprobador web](https://aruvaro-chulvi.github.io/OfflinedTours/kit/check.html) y carga tu archivo (no sale de tu navegador), o ejecuta `python kit/tours_check.py check mi_tour.json --online`.

## 3. Envíalo

Abre un issue [**Nuevo tour guiado**](https://github.com/Aruvaro-Chulvi/OfflinedTours/issues/new?template=new-tour.yml), arrastra tu archivo `.json`, añade una portada si la tienes, elige la licencia y marca las casillas. Necesitas una cuenta (gratuita) de GitHub.

El bot contesta en un par de minutos:
- ❌ **Necesita cambios:** corrige el archivo y **edita el issue** con el adjunto nuevo; se vuelve a comprobar.
- ✅ **Pasa las comprobaciones automáticas:** se abre un pull request y el issue lleva la etiqueta «pending review» (pendiente de revisión). **Todavía no está aprobado.**

## 4. La revisión

El responsable mira la ruta, las paradas, los textos en los idiomas que entiende y las notas, y puede probar el tour en Offlined. Puede pedirte cambios en el issue. **Cuando se acepta el pull request, el tour queda aprobado** y aparece en Offlined en unos minutos.

## Qué hace bueno a un tour

- Un tema claro («Castillos del Loira», «Faros de la Costa da Morte», «Pecios de la laguna de Truk»).
- Paradas que merezcan la pena y bastante cerca para que el vuelo sea corto y divertido (de 5 a 12 paradas es un buen tamaño).
- Notas que cuenten algo cierto y sorprendente, en una frase.
- Textos aptos para todos, también para niños. Sin publicidad, sin enlaces, sin política.

## Normas

- Un tour por issue o pull request, solo dentro de `tours/<tu-usuario-de-github>.<slug>/`.
- Textos en los 10 idiomas (vale la traducción con IA; revisa lo que puedas).
- Tienes que poder publicar los textos y la portada con CC BY 4.0 o CC0 1.0.
- Nadie puede cambiar el tour de otra persona: para mejorar uno publicado, abre un issue «Problema con un tour», o envía una versión nueva de tu propio tour (misma carpeta).

## Licencia

La eliges en el formulario: **CC BY 4.0** (se te cita por tu nombre) o **CC0 1.0** (dominio público). Las dos permiten a Offlined y a cualquiera usar, compartir y adaptar el tour, también comercialmente.
