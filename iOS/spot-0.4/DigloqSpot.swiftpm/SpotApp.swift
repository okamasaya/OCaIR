import SwiftUI
import UIKit
import WebKit
import UniformTypeIdentifiers

struct SpotDocument: FileDocument {
    static var readableContentTypes: [UTType] { [.json] }
    let data: Data
    init(_ data: Data) { self.data = data }
    init(configuration: ReadConfiguration) throws {
        guard let contents = configuration.file.regularFileContents else {
            throw CocoaError(.fileReadCorruptFile)
        }
        data = contents
    }
    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper {
        FileWrapper(regularFileWithContents: data)
    }
}

struct SpotHome: View {
    @State private var document: SpotDocument?
    @State private var exporting = false
    @State private var message = ""
    @State private var showMessage = false

    var body: some View {
        SpotView { json in
            document = SpotDocument(Data(json.utf8))
            exporting = true
        }
        .fileExporter(isPresented: $exporting, document: document, contentType: .json,
                      defaultFilename: "Spot-\(Int(Date().timeIntervalSince1970))") { result in
            switch result {
            case .success: message = "JSONを保存しました。"
            case .failure: message = "保存できませんでした。見本は保持しています。"
            }
            showMessage = true
        }
        .onChange(of: exporting) { _, active in
            if !active { document = nil }
        }
        .alert(message, isPresented: $showMessage) { Button("OK") {} }
    }
}

@main
struct SpotApp: App {
    var body: some Scene {
        WindowGroup { SpotHome() }
    }
}

struct SpotView: UIViewRepresentable {
    let save: (String) -> Void
    func makeCoordinator() -> Coordinator { Coordinator(save) }

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .nonPersistent()
        config.userContentController.add(context.coordinator, name: "spotSave")
        let view = WKWebView(frame: .zero, configuration: config)
        view.uiDelegate = context.coordinator
        view.loadHTMLString(spotPage, baseURL: nil)
        return view
    }

    func updateUIView(_ view: WKWebView, context: Context) {}

    final class Coordinator: NSObject, WKUIDelegate, WKScriptMessageHandler {
        let save: (String) -> Void
        init(_ save: @escaping (String) -> Void) {
            self.save = save
            super.init()
        }
        func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
            guard message.frameInfo.isMainFrame, message.name == "spotSave",
                  let json = message.body as? String, json.utf8.count <= 18_000_000 else { return }
            save(json)
        }
        func webView(_ webView: WKWebView,
                     runJavaScriptConfirmPanelWithMessage message: String,
                     initiatedByFrame frame: WKFrameInfo,
                     completionHandler: @escaping (Bool) -> Void) {
            guard let root = webView.window?.rootViewController,
                  root.presentedViewController == nil else {
                completionHandler(false)
                return
            }
            let alert = UIAlertController(title: "Digloq Spot", message: message, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "キャンセル", style: .cancel) { _ in completionHandler(false) })
            alert.addAction(UIAlertAction(title: "続ける", style: .default) { _ in completionHandler(true) })
            root.present(alert, animated: true)
        }
    }
}
