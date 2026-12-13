
from pathlib import Path

path = Path("static/index.html")
html = path.read_text(encoding="utf-8-sig")

# 1. Cargar estilos de Cropper.js
if "cropper.min.css" not in html:
    html = html.replace(
        '<title>CalculadoraMathPro | ESPE</title>',
        '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/cropperjs/1.6.2/cropper.min.css">\n<title>CalculadoraMathPro | ESPE</title>'
    )

# 2. Agregar estilos del editor
if ".crop-editor" not in html:
    html = html.replace(
        "</style>",
        """
.crop-editor{margin-top:12px;padding:10px;border:1px solid var(--line);border-radius:10px}
.crop-editor img{display:block;max-width:100%;max-height:420px}
.crop-actions{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}
.crop-actions button{flex:1;min-width:110px}
</style>"""
    )

# 3. Agregar editor de recorte
if 'id="cropEditor"' not in html:
    html = html.replace(
        '<img id="preview" class="hidden">',
        """<img id="preview" class="hidden">
  <div id="cropEditor" class="crop-editor hidden">
   <p class="note">Ajusta el recuadro para seleccionar únicamente el ejercicio.</p>
   <img id="cropImage" alt="Imagen para recortar">
   <div class="crop-actions">
    <button class="primary" onclick="applyCrop()">Confirmar recorte</button>
    <button class="secondary" onclick="cancelCrop()">Cancelar</button>
   </div>
  </div>"""
    )

# 4. Cargar Cropper.js antes del código de la calculadora
if "cropper.min.js" not in html:
    html = html.replace(
        "<script>\nlet topic=",
        '<script src="https://cdnjs.cloudflare.com/ajax/libs/cropperjs/1.6.2/cropper.min.js"></script>\n<script>\nlet topic='
    )

# 5. Sustituir las funciones de archivos, cámara y OCR
start = html.find("document.getElementById('file').addEventListener")
end = html.find("\nif ('serviceWorker' in navigator)", start)

if start == -1 or end == -1:
    raise SystemExit("No se encontraron las funciones originales. No se modificó el archivo.")

new_code = r"""
let cropper = null;
let currentImageUrl = null;

function stopCamera(){
 if(stream){
  stream.getTracks().forEach(track=>track.stop());
  stream=null;
 }
 const v=document.getElementById('video');
 v.pause();
 v.srcObject=null;
 v.classList.add('hidden');
}

function openCropEditor(src){
 const editor=document.getElementById('cropEditor');
 const image=document.getElementById('cropImage');

 if(cropper){
  cropper.destroy();
  cropper=null;
 }
 if(currentImageUrl && currentImageUrl.startsWith('blob:')){
  URL.revokeObjectURL(currentImageUrl);
 }
 currentImageUrl=src;
 image.onload=()=>{
  editor.classList.remove('hidden');
  cropper=new Cropper(image,{
   viewMode:1,
   autoCropArea:0.85,
   responsive:true,
   background:false,
   movable:true,
   zoomable:true,
   rotatable:false,
   scalable:false
  });
 };
 image.src=src;
}

document.getElementById('file').addEventListener('change',e=>{
 const f=e.target.files[0];
 if(f){
  stopCamera();
  openCropEditor(URL.createObjectURL(f));
 }
});

async function startCamera(){
 try{
  stopCamera();
  stream=await navigator.mediaDevices.getUserMedia({
   video:{facingMode:'environment'}
  });
  const v=document.getElementById('video');
  v.srcObject=stream;
  v.classList.remove('hidden');
  document.getElementById('ocrStatus').textContent='Cámara activa.';
 }catch(e){
  document.getElementById('ocrStatus').textContent='No se pudo abrir la cámara. Usa seleccionar imagen o permite el acceso.';
 }
}

function takePhoto(){
 if(!stream){
  document.getElementById('ocrStatus').textContent='Primero abre la cámara.';
  return;
 }
 const v=document.getElementById('video');
 const c=document.getElementById('canvas');

 if(!v.videoWidth || !v.videoHeight){
  document.getElementById('ocrStatus').textContent='Espera a que la cámara esté lista.';
  return;
 }

 c.width=v.videoWidth;
 c.height=v.videoHeight;
 c.getContext('2d').drawImage(v,0,0);
 const url=c.toDataURL('image/png');

 stopCamera();
 openCropEditor(url);
 document.getElementById('ocrStatus').textContent='Cámara cerrada. Recorta el ejercicio y confirma.';
}

function applyCrop(){
 if(!cropper)return;

 const canvas=cropper.getCroppedCanvas({
  maxWidth:2000,
  maxHeight:2000,
  imageSmoothingEnabled:true,
  imageSmoothingQuality:'high'
 });

 if(!canvas){
  document.getElementById('ocrStatus').textContent='No se pudo recortar la imagen.';
  return;
 }

 const preview=document.getElementById('preview');
 preview.src=canvas.toDataURL('image/png');
 preview.classList.remove('hidden');

 cropper.destroy();
 cropper=null;
 document.getElementById('cropEditor').classList.add('hidden');
 document.getElementById('ocrStatus').textContent='Recorte listo. Pulsa Reconocer texto.';
}

function cancelCrop(){
 if(cropper){
  cropper.destroy();
  cropper=null;
 }
 document.getElementById('cropEditor').classList.add('hidden');
 document.getElementById('ocrStatus').textContent='Recorte cancelado.';
}

async function recognize(){
 const img=document.getElementById('preview');
 if(!img.src){
  document.getElementById('ocrStatus').textContent='Primero toma o selecciona una imagen y confirma el recorte.';
  return;
 }

 document.getElementById('ocrStatus').textContent='Reconociendo texto...';
 try{
  const r=await Tesseract.recognize(img.src,'eng');
  let text=r.data.text.replace(/\s+/g,' ').trim();
  text=text.replace(/[Ã—]/g,'*').replace(/[âˆ’]/g,'-');
  mf.setValue(text);
  document.getElementById('ocrStatus').textContent='Texto reconocido. Revisa la expresión en el editor; el OCR puede confundir símbolos matemáticos.';
 }catch(e){
  document.getElementById('ocrStatus').textContent='No se pudo reconocer la imagen.';
 }
}
"""

html = html[:start] + new_code + html[end:]

path.write_text(html, encoding="utf-8")
print("Actualización aplicada correctamente.")
