// Cloud Function chamada pelo painel do administrador para trocar o usuário
// e/ou redefinir a senha de um aluno. Só o Admin SDK pode alterar a conta de
// outra pessoa no Firebase Auth, por isso essa parte roda no servidor.
const { onCall, HttpsError } = require("firebase-functions/v2/https");
const admin = require("firebase-admin");

admin.initializeApp();

// Mesmo domínio do index.html: "alunos." + projectId + ".firebaseapp.com"
const PROJECT_ID = process.env.GCLOUD_PROJECT
  || JSON.parse(process.env.FIREBASE_CONFIG || "{}").projectId;
const STUDENT_EMAIL_DOMAIN = `alunos.${PROJECT_ID}.firebaseapp.com`;
const USERNAME_RE = /^[a-z0-9._-]{3,40}$/;
const MIN_PASSWORD = 6;

exports.definirCredenciaisAluno = onCall({ region: "southamerica-east1" }, async (request) => {
  if (!request.auth) {
    throw new HttpsError("unauthenticated", "Faça login como administrador.");
  }

  const db = admin.firestore();
  const adminDoc = await db.doc(`admins/${request.auth.uid}`).get();
  if (!adminDoc.exists) {
    throw new HttpsError("permission-denied", "Apenas administradores podem alterar acessos.");
  }

  const { alunoId, usuario, senha } = request.data || {};
  if (typeof alunoId !== "string" || !alunoId) {
    throw new HttpsError("invalid-argument", "Aluno não informado.");
  }

  const alunoRef = db.doc(`alunos/${alunoId}`);
  const alunoSnap = await alunoRef.get();
  if (!alunoSnap.exists) {
    throw new HttpsError("not-found", "Aluno não encontrado.");
  }

  const authUpdate = {};
  let novoUsuario = null;

  if (usuario !== undefined && usuario !== null && usuario !== "") {
    novoUsuario = String(usuario).trim().toLowerCase();
    if (!USERNAME_RE.test(novoUsuario)) {
      throw new HttpsError("invalid-argument", "Usuário inválido: use de 3 a 40 caracteres entre letras minúsculas, números, ponto, hífen ou sublinhado.");
    }
    authUpdate.email = `${novoUsuario}@${STUDENT_EMAIL_DOMAIN}`;
  }

  if (senha !== undefined && senha !== null && senha !== "") {
    const novaSenha = String(senha).trim();
    if (novaSenha.length < MIN_PASSWORD) {
      throw new HttpsError("invalid-argument", `A senha precisa ter pelo menos ${MIN_PASSWORD} caracteres.`);
    }
    authUpdate.password = novaSenha;
  }

  if (!Object.keys(authUpdate).length) {
    throw new HttpsError("invalid-argument", "Nada para alterar.");
  }

  try {
    await admin.auth().updateUser(alunoId, authUpdate);
  } catch (err) {
    if (err.code === "auth/email-already-exists") {
      throw new HttpsError("already-exists", "Este usuário já está em uso por outro aluno.");
    }
    if (err.code === "auth/user-not-found") {
      throw new HttpsError("failed-precondition", "Este aluno ainda não tem login no Firebase Auth. Rode o script de migração (veja o README).");
    }
    throw new HttpsError("internal", "Não foi possível atualizar o acesso.");
  }

  if (novoUsuario) {
    await alunoRef.update({ usuario: novoUsuario });
  }

  return { ok: true };
});
