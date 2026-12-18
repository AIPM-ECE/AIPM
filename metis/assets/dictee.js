/* Dictée : bouton micro qui transforme la voix en texte (Web Speech API du navigateur).
   Marche dans Edge et Chrome (la reconnaissance passe par le service vocal du navigateur, donc il faut
   Internet). Le texte reconnu est renvoyé à Streamlit par le déclencheur « texte ».
   data : { langue: "fr-FR" | "en-US", mots: {texte français: traduction} } */
let MOTS = {};
const T = (s) => (MOTS[s] ?? s);

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  MOTS = (data && data.mots) || {};
  const langue = (data && data.langue) || "fr-FR";
  let racine = parentElement.querySelector(".dictee");
  if (racine && racine.dataset.langue === langue && racine.dataset.mots === JSON.stringify(MOTS)) return;
  if (racine && racine._reco) racine._reco.abort();
  if (!racine) {
    racine = document.createElement("div");
    racine.className = "dictee";
    parentElement.appendChild(racine);
  }
  racine.dataset.langue = langue;
  racine.dataset.mots = JSON.stringify(MOTS);
  racine.replaceChildren();

  const bouton = document.createElement("button");
  bouton.type = "button";
  bouton.className = "dt-bouton";
  bouton.innerHTML = '<span class="dt-icone" aria-hidden="true"></span><span class="dt-label"></span>';
  const label = bouton.querySelector(".dt-label");
  const apercu = document.createElement("div");
  apercu.className = "dt-apercu";
  apercu.setAttribute("aria-live", "polite");
  racine.append(bouton, apercu);

  const Reco = window.SpeechRecognition || window.webkitSpeechRecognition;
  const repos = () => { bouton.classList.remove("ecoute"); label.textContent = T("Dicter"); bouton.title = T("Parler au lieu d'écrire"); };
  if (!Reco) {
    bouton.disabled = true;
    label.textContent = T("Dicter");
    bouton.title = T("La dictée marche dans Edge ou Chrome.");
    return;
  }
  repos();

  let reco = null, final = "", annule = false;
  const afficher = (texte, classe = "") => {
    apercu.textContent = texte;
    apercu.className = "dt-apercu" + (texte ? " visible " + classe : "");
  };

  bouton.addEventListener("click", () => {
    if (reco) { reco.stop(); return; }                 // 2e clic : on arrête et on envoie
    reco = new Reco();
    racine._reco = reco;
    reco.lang = langue;
    reco.interimResults = true;
    reco.continuous = true;
    final = ""; annule = false;
    reco.onstart = () => {
      bouton.classList.add("ecoute");
      label.textContent = T("J'écoute… clique pour envoyer");
      bouton.title = T("Clique pour arrêter et envoyer");
      afficher(T("Parle, je t'écoute…"), "attente");
    };
    reco.onresult = (ev) => {
      let provisoire = "";
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const r = ev.results[i];
        if (r.isFinal) final += r[0].transcript + " ";
        else provisoire += r[0].transcript;
      }
      afficher((final + provisoire).trim());
    };
    reco.onerror = (ev) => {
      annule = true;
      const messages = {
        "not-allowed": "Autorise le micro pour cette page (icône à gauche de l'adresse).",
        "service-not-allowed": "Autorise le micro pour cette page (icône à gauche de l'adresse).",
        "no-speech": "Je n'ai rien entendu : réessaie en parlant près du micro.",
        "audio-capture": "Aucun micro trouvé sur cet ordinateur.",
        "network": "La dictée a besoin d'Internet (service vocal du navigateur).",
      };
      afficher(T(messages[ev.error] || "La dictée s'est arrêtée : réessaie."), "erreur");
    };
    reco.onend = () => {
      reco = null;
      racine._reco = null;
      repos();
      const texte = final.trim();
      if (texte && !annule) {
        afficher("");
        setTriggerValue("texte", texte);
      } else if (!annule) {
        afficher("");
      }
    };
    try { reco.start(); } catch (e) { reco = null; afficher(T("La dictée s'est arrêtée : réessaie."), "erreur"); }
  });
}
