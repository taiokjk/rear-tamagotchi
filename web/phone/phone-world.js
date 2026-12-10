window.PhoneWorld = window.PhoneWorld || {};
PhoneWorld.layout();
// A viewport zoom change (front-screen UI size) changes CSS px per device px; re-derive every size.
if (window.visualViewport) window.visualViewport.addEventListener('resize', () => PhoneWorld.layout());
