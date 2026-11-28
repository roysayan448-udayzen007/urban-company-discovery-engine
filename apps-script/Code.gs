/**
 * Urban Company - Discovery Engine (Apps Script web app)
 *
 * Everything runs in the browser: the evidence and the answer logic live inside index.html,
 * so this file only has to serve the page. No API keys, no external calls, no spreadsheet.
 *
 * Deploy: Extensions-free path -> script.google.com -> New project -> paste these two files
 *         -> Deploy > New deployment > type "Web app" -> Execute as: Me
 *            Who has access: Anyone -> Deploy -> copy the /exec URL.
 */
function doGet(e) {
  var t = HtmlService.createTemplateFromFile('index');
  return t.evaluate()
    .setTitle('Discovery Engine')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1')
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}

/** Lets index.html pull in other files later, e.g. <?!= include('styles') ?> */
function include(filename) {
  return HtmlService.createHtmlOutputFromFile(filename).getContent();
}
