// swift-tools-version: 5.9
import PackageDescription
import AppleProductTypes

let package = Package(
    name: "DigloqSpot",
    platforms: [.iOS("17.0")],
    products: [
        .iOSApplication(
            name: "Digloq Spot",
            targets: ["AppModule"],
            bundleIdentifier: "org.digloq.spot.preview",
            displayVersion: "0.4",
            bundleVersion: "4",
            appIcon: .placeholder(icon: .star),
            accentColor: .presetColor(.purple),
            supportedDeviceFamilies: [.pad, .phone],
            supportedInterfaceOrientations: [
                .portrait, .landscapeRight, .landscapeLeft,
                .portraitUpsideDown(.when(deviceFamilies: [.pad]))
            ],
            capabilities: [.camera(purposeString: "見本や比較用の画像を撮影するために使います。")]
        )
    ],
    targets: [.executableTarget(name: "AppModule", path: ".")]
)
