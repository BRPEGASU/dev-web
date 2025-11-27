document.addEventListener('DOMContentLoaded', () => {
    
  
    const uploadForm = document.querySelector('form[action="/upload"]');
    
    if (uploadForm) {
        const fileInput = document.getElementById('file');
        const fileLabel = document.querySelector('.upload-label');
        const submitBtn = uploadForm.querySelector('button[type="submit"]');

        fileInput.addEventListener('change', (e) => {
            const count = e.target.files.length;
            if (count > 0) {
                fileLabel.innerHTML = `📂 <strong>${count}</strong> arquivo(s) pronto(s) para envio`;
                fileLabel.style.backgroundColor = '#e3f2fd';
                fileLabel.style.color = '#0d47a1'; 
                fileLabel.style.borderColor = '#0d47a1';
            } else {
                fileLabel.innerHTML = '📂 Selecione arquivos CSV (Permite múltiplos)';
                fileLabel.style.backgroundColor = '';
                fileLabel.style.color = '';
            }
        });

        uploadForm.addEventListener('submit', (e) => {
            if (fileInput.files.length === 0) {
                e.preventDefault();
                alert("Por favor, selecione pelo menos um arquivo CSV.");
                return;
            }

            
            submitBtn.disabled = true;
            submitBtn.innerHTML = `
                <span class="spinner-border"></span> 
                🚀 Processando com IA... Aguarde
            `;
            submitBtn.style.opacity = "0.8";
            submitBtn.style.cursor = "wait";
        });
    }


    const alerts = document.querySelectorAll('.alert');
    if (alerts.length > 0) {
        setTimeout(() => {
            alerts.forEach(alert => {
                alert.style.transition = "opacity 0.5s ease";
                alert.style.opacity = "0";
                setTimeout(() => alert.remove(), 500); 
            });
        }, 5000); 
    }
});