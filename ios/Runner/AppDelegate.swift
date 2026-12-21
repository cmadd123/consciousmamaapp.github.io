import UIKit
import Flutter
import flutter_local_notifications

// UIScene lifecycle (required for apps built with the iOS 27 SDK / Xcode 27,
// otherwise the app is killed at launch). The scene is configured in
// Info.plist (UIApplicationSceneManifest -> FlutterSceneDelegate), and the
// Flutter engine is created implicitly by Main.storyboard's FlutterViewController.
// Anything that needs the engine (plugins, method channels) therefore goes in
// didInitializeImplicitFlutterEngine, NOT in didFinishLaunching: under scenes
// `window` is nil at launch, so the old window?.rootViewController lookup is gone.
@main
@objc class AppDelegate: FlutterAppDelegate, FlutterImplicitEngineDelegate {
  private let appGroupId = "group.com.momrise.app"
  private let sharedKey = "SharedData"
  private var pendingSharedData: [String: Any]? = nil
  private var sharingChannel: FlutterMethodChannel? = nil

  override func application(
    _ application: UIApplication,
    didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
  ) -> Bool {
    // Required for flutter_local_notifications background isolates.
    FlutterLocalNotificationsPlugin.setPluginRegistrantCallback { (registry) in
      GeneratedPluginRegistrant.register(with: registry)
    }

    // Notification delegate must be set before launch returns.
    UNUserNotificationCenter.current().delegate = self as UNUserNotificationCenterDelegate

    // Share Extension hand-off when the app is already running: the extension
    // writes to the App Group and then opens the app. Under scenes the app
    // delegate's openURL is no longer called, so push the data to Flutter
    // whenever the app becomes active instead.
    NotificationCenter.default.addObserver(
      self,
      selector: #selector(appDidBecomeActive),
      name: UIApplication.didBecomeActiveNotification,
      object: nil
    )

    // Check for shared data on cold start (Dart pulls it via getSharedData).
    checkForSharedData()

    return super.application(application, didFinishLaunchingWithOptions: launchOptions)
  }

  func didInitializeImplicitFlutterEngine(_ engineBridge: FlutterImplicitEngineBridge) {
    GeneratedPluginRegistrant.register(with: engineBridge.pluginRegistry)

    let channel = FlutterMethodChannel(
      name: "com.momrise.app/sharing",
      binaryMessenger: engineBridge.applicationRegistrar.messenger()
    )
    channel.setMethodCallHandler { [weak self] call, result in
      switch call.method {
      case "getSharedData":
        if let data = self?.consumeSharedData() {
          result(data)
        } else {
          result(nil)
        }
      case "clearSharedData":
        self?.clearSharedData()
        result(nil)
      default:
        result(FlutterMethodNotImplemented)
      }
    }
    sharingChannel = channel
  }

  @objc private func appDidBecomeActive() {
    guard let channel = sharingChannel else { return }
    if let data = consumeSharedData() {
      channel.invokeMethod("onSharedData", arguments: data)
    }
  }

  private func checkForSharedData() {
    let userDefaults = UserDefaults(suiteName: appGroupId)
    if let data = userDefaults?.dictionary(forKey: sharedKey) {
      pendingSharedData = data
    }
  }

  private func consumeSharedData() -> [String: Any]? {
    checkForSharedData()
    let data = pendingSharedData
    pendingSharedData = nil
    clearSharedData()
    return data
  }

  private func clearSharedData() {
    let userDefaults = UserDefaults(suiteName: appGroupId)
    userDefaults?.removeObject(forKey: sharedKey)
    userDefaults?.synchronize()
  }
}
