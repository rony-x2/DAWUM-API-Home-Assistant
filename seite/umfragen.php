<?php
/*
 * umfragen.php – reicht newest_surveys.json von DAWUM für die Vorführung der Projektseite durch.
 *
 * Holt die Datei höchstens einmal je Stunde (Zwischenspeicher auf dem Server), damit die Besucherinnen und
 * Besucher der Seite nicht selbst bei api.dawum.de anfragen und DAWUM nur einen Abruf je Stunde sieht.
 * Ist DAWUM nicht erreichbar, kommt der letzte gespeicherte Stand. Keine Eingaben, keine Protokolle.
 *
 * Daten: DAWUM (https://dawum.de), Philipp Guttmann, Lizenz ODC-ODbL 1.0 – die Lizenzangaben der Datei
 * (Database.License) bleiben unverändert erhalten.
 */

declare(strict_types=1);

const DAWUM_QUELLE = 'https://api.dawum.de/newest_surveys.json';
const DAWUM_LEBENSDAUER = 3600;   // Sekunden

function dawum_speicherort(): string
{
    $heim = getenv('HOME') ?: dirname($_SERVER['DOCUMENT_ROOT'] ?? __DIR__);
    $ordner = is_dir("$heim/.tmp") && is_writable("$heim/.tmp") ? "$heim/.tmp" : sys_get_temp_dir();
    return "$ordner/dawum_umfragen.json";
}

function dawum_holen(): ?string
{
    $c = curl_init(DAWUM_QUELLE);
    curl_setopt_array($c, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => 15,
        CURLOPT_CONNECTTIMEOUT => 5,
        CURLOPT_USERAGENT => 'poc.deutschkaemer.info (Projektseite DAWUM fuer Home Assistant)',
        CURLOPT_HTTPHEADER => ['Accept: application/json'],
    ]);
    $roh = curl_exec($c);
    $code = curl_getinfo($c, CURLINFO_HTTP_CODE);
    if ($code !== 200 || !is_string($roh) || $roh === '') {
        return null;
    }
    $daten = json_decode($roh, true);
    return is_array($daten) && isset($daten['Surveys']) && is_array($daten['Surveys']) ? $roh : null;
}

$datei = dawum_speicherort();
$alter = is_file($datei) ? time() - (int) filemtime($datei) : PHP_INT_MAX;
$inhalt = null;

if ($alter > DAWUM_LEBENSDAUER) {
    $inhalt = dawum_holen();
    if ($inhalt !== null) {
        $tmp = $datei . '.' . getmypid();
        $ctx = stream_context_create(['stream' => ['error_mode' => StreamErrorMode::Exception]]);
        try {
            if (file_put_contents($tmp, $inhalt, 0, $ctx) === strlen($inhalt)) {
                rename($tmp, $datei, $ctx);
            }
        } catch (StreamException $e) {   // ohne Zwischenspeicher weiter, die Daten liegen ja vor
            error_log('dawum umfragen: ' . $e->getMessage());
        }
        $alter = 0;
    }
}
if ($inhalt === null && is_file($datei)) {
    $inhalt = (string) file_get_contents($datei);
}

if ($inhalt === null || $inhalt === '') {
    http_response_code(502);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    echo '{"fehler":"DAWUM ist gerade nicht erreichbar."}';
    exit;
}

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: public, max-age=' . clamp(DAWUM_LEBENSDAUER - $alter, 60, DAWUM_LEBENSDAUER));
header('X-Content-Type-Options: nosniff');
echo $inhalt;
