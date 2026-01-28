cmake_minimum_required(VERSION 3.24)

project(KRunnerClipboardKcm LANGUAGES CXX)

set(QT_MIN_VERSION "6.6.0")
set(KF6_MIN_VERSION "6.0.0")

find_package(ECM ${KF6_MIN_VERSION} REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

find_package(Qt6 ${QT_MIN_VERSION} REQUIRED COMPONENTS Core Widgets)
find_package(KF6 ${KF6_MIN_VERSION} REQUIRED COMPONENTS CoreAddons I18n Config KCMUtils)

kcoreaddons_add_plugin(kcm_krunner_clipboard
    INSTALL_NAMESPACE "kf6/krunner/kcms"
    SOURCES triggerwordskcm.cpp
)

target_link_libraries(kcm_krunner_clipboard
    Qt6::Core
    Qt6::Widgets
    KF6::CoreAddons
    KF6::I18n
    KF6::ConfigCore
    KF6::KCMUtils
)

target_compile_definitions(kcm_krunner_clipboard PRIVATE
    RUNNER_ID="clipboard"
    DEFAULT_TRIGGER="clip"
    PLUGIN_JSON="kcm_krunner_clipboard.json"
    TRANSLATION_DOMAIN="kcm_krunner_clipboard"
    QT_NO_CAST_FROM_ASCII
    QT_NO_CAST_TO_ASCII
)
