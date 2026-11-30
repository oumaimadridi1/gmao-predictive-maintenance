export async function api(chemin, corps) {
  const reponse = await fetch(chemin, {
    method: corps ? "POST" : "GET",
    headers: { "Content-Type": "application/json", Authorization: sessionStorage.getItem("jeton") || "" },
    body: corps ? JSON.stringify(corps) : undefined,
  });
  if (reponse.status === 401 && chemin !== "/api/connexion") { sessionStorage.clear(); location.reload(); }
  if (!reponse.ok) throw new Error((await reponse.json()).detail);
  return reponse.json();
}

export const heure = (iso) => (iso ? new Date(iso).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" }) : "—");
