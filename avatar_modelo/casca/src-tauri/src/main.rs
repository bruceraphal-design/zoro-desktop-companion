// Casca transparente leve do avatar Live2D do Zoro (Tauri/WebView2).
//
// Janela sem borda, transparente e sempre no topo (tauri.conf.json),
// apontando para o palco local servido pelo lancador Python
// (01_sistema/avatar_live2d.py). A URL efetiva (porta real, que muda se
// a fixa estiver ocupada) vem como argumento do lancador; sem argumento
// vale a porta fixa do tauri.conf.json. O palco pede click-through
// quando o mouse esta sobre pixel vazio; sobre o personagem o clique vale
// e arrasta a janela. Metodo inspirado no echan/Hikari (MIT); codigo proprio.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri::Manager;

#[tauri::command]
fn definir_click_through(janela: tauri::WebviewWindow, atravessar: bool) {
    // Erro aqui nao derruba o avatar: no pior caso o clique nao atravessa.
    let _ = janela.set_ignore_cursor_events(atravessar);
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![definir_click_through])
        .setup(|app| {
            if let Some(janela) = app.get_webview_window("avatar") {
                // URL efetiva do lancador (argv[1]): so palco local.
                if let Some(url) = std::env::args().nth(1) {
                    if url.starts_with("http://127.0.0.1:") {
                        if let Ok(destino) = url.parse::<tauri::Url>() {
                            let _ = janela.navigate(destino);
                        }
                    }
                }
                // Canto inferior direito, como um companheiro de desktop.
                if let Ok(Some(monitor)) = janela.current_monitor() {
                    let tela = monitor.size();
                    let escala = monitor.scale_factor();
                    let largura = (420.0 * escala) as i32;
                    let altura = (560.0 * escala) as i32;
                    let _ = janela.set_position(tauri::PhysicalPosition::new(
                        tela.width as i32 - largura - 16,
                        tela.height as i32 - altura - 48,
                    ));
                }
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("erro ao abrir a casca do avatar");
}
