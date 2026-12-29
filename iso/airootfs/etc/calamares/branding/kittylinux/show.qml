// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 KittyLinux contributors
import QtQuick
import calamares.slideshow 1.0

Presentation {
    id: presentation

    Timer {
        interval: 10000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    Slide {
        Rectangle { anchors.fill: parent; color: "#1A1A1A" }
        Column {
            anchors.centerIn: parent
            spacing: 16
            Image { source: "file:///usr/share/pixmaps/kittylinux.png"; width: 140; height: 140; fillMode: Image.PreserveAspectFit; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "Installing KittyLinux"; color: "#FF5FAF"; font.pixelSize: 26; font.bold: true; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "This downloads the newest packages, so it can take a while."; color: "white"; font.pixelSize: 16; anchors.horizontalCenter: parent.horizontalCenter }
        }
    }

    Slide {
        Rectangle { anchors.fill: parent; color: "#1A1A1A" }
        Column {
            anchors.centerIn: parent
            spacing: 16
            Image { source: "file:///usr/share/pixmaps/kittylinux.png"; width: 140; height: 140; fillMode: Image.PreserveAspectFit; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "Safe updates"; color: "#FF5FAF"; font.pixelSize: 26; font.bold: true; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "kitty-update takes a snapshot first, so a bad update can be undone."; color: "white"; font.pixelSize: 16; anchors.horizontalCenter: parent.horizontalCenter }
        }
    }

    Slide {
        Rectangle { anchors.fill: parent; color: "#1A1A1A" }
        Column {
            anchors.centerIn: parent
            spacing: 16
            Image { source: "file:///usr/share/pixmaps/kittylinux.png"; width: 140; height: 140; fillMode: Image.PreserveAspectFit; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "Game on"; color: "#FF5FAF"; font.pixelSize: 26; font.bold: true; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "kitty-suite -gaming adds Steam, Lutris, Heroic, Wine and MangoHud."; color: "white"; font.pixelSize: 16; anchors.horizontalCenter: parent.horizontalCenter }
        }
    }

    Slide {
        Rectangle { anchors.fill: parent; color: "#1A1A1A" }
        Column {
            anchors.centerIn: parent
            spacing: 16
            Image { source: "file:///usr/share/pixmaps/kittylinux.png"; width: 140; height: 140; fillMode: Image.PreserveAspectFit; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "Private"; color: "#FF5FAF"; font.pixelSize: 26; font.bold: true; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "No telemetry, no account and no ads."; color: "white"; font.pixelSize: 16; anchors.horizontalCenter: parent.horizontalCenter }
        }
    }

    Slide {
        Rectangle { anchors.fill: parent; color: "#1A1A1A" }
        Column {
            anchors.centerIn: parent
            spacing: 16
            Image { source: "file:///usr/share/pixmaps/kittylinux.png"; width: 140; height: 140; fillMode: Image.PreserveAspectFit; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "Need help?"; color: "#FF5FAF"; font.pixelSize: 26; font.bold: true; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "Ask on github.com/KittyLinux/kittylinux/discussions"; color: "white"; font.pixelSize: 16; anchors.horizontalCenter: parent.horizontalCenter }
        }
    }

    function onActivate() { presentation.currentSlide = 0 }
    function onLeave() { }
}
