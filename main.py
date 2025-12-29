from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import requests
import os
from pathlib import Path
import img2pdf
import time
import sys

# --- Configuración del Web Scraping y Archivos ---
BASE_URL = "https://lectormangaa.com/biblioteca/checkmate/"
MANHWA_NAME = "checkmate"
START_CHAPTER = 61
END_CHAPTER = 114
# Filtro de peso de imagen ELIMINADO

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
}

# --- Inicialización Global del Navegador ---
chrome_options = Options()
chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")

try:
    print("Iniciando conexión a la sesión de Chrome ya abierta (Puerto 9222)...")
    DRIVER = webdriver.Chrome(options=chrome_options) 
    print("✅ Conexión exitosa. Usando la sesión que resolviste manualmente.")
except Exception as e:
    print(f"❌ ERROR al conectar con el navegador. Asegúrate de haber ejecutado el comando de depuración.")
    sys.exit(1)


def get_image_urls(chapter_url: str) -> list[str]:
    """
    Navega a la URL usando la sesión ya autenticada y extrae las URLs de las imágenes.
    """
    print(f"  -> Navegando a: {chapter_url} usando la sesión remota.")
    try:
        DRIVER.get(chapter_url)
        
        # Espera para la carga de contenido
        time.sleep(5) 
        
        html_content = DRIVER.page_source
        soup = BeautifulSoup(html_content, 'html.parser')

        image_tags = soup.select('div.reading-content img')

        urls = [
            img.get('data-src') or img.get('src')
            for img in image_tags
            if img.get('data-src') or img.get('src')
        ]
        
        if not urls:
             print("  ⚠️ No se encontraron imágenes. Verifique si la página cargó el contenido.")
             
        return urls
        
    except Exception as e:
        print(f"  ❌ Error en Selenium al acceder a la URL {chapter_url}: {e}")
        return []


def process_chapter(chapter_number: int, parent_dir: Path):
    """
    Procesa un capítulo: obtiene URLs, descarga imágenes WebP y las convierte a PDF.
    """
    chapter_url = f"{BASE_URL}capitulo-{chapter_number}/"
    image_urls = get_image_urls(chapter_url)

    if not image_urls:
        print(f"  🤷 No se encontraron imágenes para el Capítulo {chapter_number:02d}. Saltando.")
        return

    chapter_dir = parent_dir / f"Capitulo_{chapter_number:02d}"
    chapter_dir.mkdir(parents=True, exist_ok=True)
    pdf_filepath = chapter_dir / f"{MANHWA_NAME}_Capitulo_{chapter_number:02d}.pdf"

    downloaded_images_paths = []

    print(f"  - Se encontraron {len(image_urls)} imágenes. Comenzando descarga.")

    for i, img_url in enumerate(image_urls):
        print(f"    - Procesando imagen {i+1}/{len(image_urls)}: {img_url[:60]}...")
        try:
            # 2. Descargar el contenido de la imagen usando requests
            img_response = requests.get(img_url, stream=True, headers=HEADERS)
            img_response.raise_for_status()

            # *** FILTRO DE PESO ELIMINADO ***
            
            image_data = img_response.content
            
            # 4. Guardar la imagen con la extensión .webp
            image_filename = f"pagina_{i+1:02d}.webp" 
            image_path = chapter_dir / image_filename
            with open(image_path, 'wb') as f:
                f.write(image_data)

            downloaded_images_paths.append(image_path)
            print(f"      ✅ Descargada ({len(image_data)/1024**2:.2f}MB, Formato WebP).")

        except Exception as e:
            print(f"      ❌ Error al descargar la imagen {img_url}: {e}")

        time.sleep(0.5)

    # 5. Convertir las imágenes WebP a PDF y limpiar
    if downloaded_images_paths:
        print("\n  ** Convirtiendo imágenes WebP a PDF... **")
        try:
            downloaded_images_paths.sort() 

            with open(pdf_filepath, "wb") as f:
                f.write(img2pdf.convert([str(p) for p in downloaded_images_paths]))

            print(f"  🎉 PDF creado exitosamente: {pdf_filepath}")

            for p in downloaded_images_paths:
                os.remove(p)
            print("  🧹 Imágenes temporales eliminadas.")

        except Exception as e:
            print(f"  ❌ Error al crear el PDF: {e}")
    else:
        print("  ⚠️ No se descargó ninguna imagen.")


def main():
    """
    Función principal para iterar sobre los capítulos y cerrar la conexión al finalizar.
    """
    print(f"Iniciando descarga de '{MANHWA_NAME}' desde el Capítulo {START_CHAPTER:02d} hasta el {END_CHAPTER:02d}.")

    parent_dir = Path(MANHWA_NAME.replace(" ", "_"))
    parent_dir.mkdir(parents=True, exist_ok=True)
    print(f"Carpeta principal creada: {parent_dir.resolve()}")
    print("---")

    try:
        for chapter in range(START_CHAPTER, END_CHAPTER + 1):
            print(f"\n--- 📖 Procesando Capítulo {chapter:02d} ---")
            process_chapter(chapter, parent_dir)
            
            time.sleep(3) 
            
    finally:
        if 'DRIVER' in globals() and DRIVER:
            DRIVER.quit()
            print("\n✅ Conexión con el navegador cerrada. Proceso Finalizado.")


if __name__ == "__main__":
    main()