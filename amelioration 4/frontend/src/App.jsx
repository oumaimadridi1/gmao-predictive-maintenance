import { useState } from "react";
import { api } from "./api.js";
import Supervision from "./Supervision.jsx";
import Maintenance from "./Maintenance.jsx";
import Indicateurs from "./Indicateurs.jsx";

const PAGES = { Supervision, Maintenance, Indicateurs };

export default function App() {
  const [compte, setCompte] = useState(JSON.parse(sessionStorage.getItem("compte")));
  const [page, setPage] = useState("Supervision");

  if (!compte) return <Connexion onConnexion={setCompte} />;

  const Page = PAGES[page];
  const responsable = compte.role === "responsable";
  return (
    <div className="cadre">
      <aside className="menu">
        <div className="marque">GMAO<span>Convoyeur de tri</span></div>
        {Object.keys(PAGES).map((nom) => (
          <button key={nom} className={nom === page ? "actif" : ""} onClick={() => setPage(nom)}>{nom}</button>
        ))}
        {responsable && <>
          <div className="separateur" />
          <button onClick={() => api("/api/relancer", {})}>↻ Relancer la simulation</button>
          <a href="#" onClick={sauvegarder}>⤓ Sauvegarder la base</a>
        </>}
        <div className="compte">
          {compte.nom}
          <button onClick={() => { sessionStorage.clear(); setCompte(null); }}>Se déconnecter</button>
        </div>
      </aside>
      <main><Page role={compte.role} /></main>
    </div>
  );
}

async function sauvegarder(e) {
  e.preventDefault();
  const reponse = await fetch("/api/sauvegarde", { headers: { Authorization: sessionStorage.getItem("jeton") } });
  const lien = document.createElement("a");
  lien.href = URL.createObjectURL(await reponse.blob());
  lien.download = "sauvegarde_gmao.db";
  lien.click();
}

function Connexion({ onConnexion }) {
  const [erreur, setErreur] = useState("");

  async function valider(e) {
    e.preventDefault();
    const champs = new FormData(e.target);
    try {
      const compte = await api("/api/connexion", { identifiant: champs.get("id"), mot_de_passe: champs.get("mdp") });
      sessionStorage.setItem("jeton", compte.jeton);
      sessionStorage.setItem("compte", JSON.stringify(compte));
      onConnexion(compte);
    } catch (err) {
      setErreur(err.message);
    }
  }

  return (
    <div className="ecran-connexion">
      <form className="carte connexion" onSubmit={valider}>
        <div className="marque sombre">GMAO<span>Convoyeur de tri · La Poste Tunisienne</span></div>
        <input name="id" placeholder="Identifiant" />
        <input name="mdp" type="password" placeholder="Mot de passe" />
        {erreur && <p className="erreur">{erreur}</p>}
        <button className="bouton">Se connecter</button>
        <p className="aide">operateur / technicien / responsable — mot de passe : identifiant + 123</p>
      </form>
    </div>
  );
}
