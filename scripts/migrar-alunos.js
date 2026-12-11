// Migra os alunos da versão antiga (senha gravada no Firestore) para o Firebase Auth.
//
// Para cada documento em alunos/ que ainda não está ligado a um login:
//   1. cria o login no Firebase Auth com o mesmo usuário e a mesma senha de antes;
//   2. copia a ficha e as subcoleções (acessos, avaliacoes, pagamentos) para alunos/{uid};
//   3. apaga o documento antigo e o campo "senha".
// Os alunos continuam entrando com o mesmo usuário e a mesma senha.
//
// Uso (dentro da pasta scripts/):
//   npm install
//   export GOOGLE_APPLICATION_CREDENTIALS=/caminho/para/chave-da-conta-de-servico.json
//   node migrar-alunos.js              -> SIMULAÇÃO: só mostra o que faria
//   node migrar-alunos.js --executar   -> aplica as mudanças
//
// Faça um backup (export do Firestore) antes de rodar com --executar.

const admin = require("firebase-admin");

// Precisa ser igual ao STUDENT_EMAIL_DOMAIN do index.html.
const STUDENT_EMAIL_DOMAIN = "alunos.mr-academia-c2c59.firebaseapp.com";
const USERNAME_RE = /^[a-z0-9._-]{3,40}$/;
const MIN_PASSWORD = 6;
const SUBCOLLECTIONS = ["acessos", "avaliacoes", "pagamentos"];

const EXECUTAR = process.argv.includes("--executar");

admin.initializeApp({ projectId: "mr-academia-c2c59" });
const db = admin.firestore();
const auth = admin.auth();

async function getAuthUser(fn) {
  try {
    return await fn();
  } catch (err) {
    if (err.code === "auth/user-not-found") return null;
    throw err;
  }
}

async function copyStudent(oldRef, newRef, data) {
  const writer = db.bulkWriter();
  writer.set(newRef, data);
  for (const sub of SUBCOLLECTIONS) {
    const snap = await oldRef.collection(sub).get();
    snap.docs.forEach(d => writer.set(newRef.collection(sub).doc(d.id), d.data()));
  }
  await writer.close();

  const deleter = db.bulkWriter();
  for (const sub of SUBCOLLECTIONS) {
    const snap = await oldRef.collection(sub).get();
    snap.docs.forEach(d => deleter.delete(d.ref));
  }
  deleter.delete(oldRef);
  await deleter.close();
}

async function main() {
  console.log(EXECUTAR ? "=== EXECUTANDO A MIGRAÇÃO ===" : "=== SIMULAÇÃO (nada será alterado; use --executar para aplicar) ===");

  const snap = await db.collection("alunos").get();
  const report = { migrados: [], jaOk: [], senhaRemovida: [], pendentes: [] };

  for (const doc of snap.docs) {
    const data = doc.data();
    const nome = data.nome || "(sem nome)";

    // Já está no formato novo: o ID do documento é um uid do Auth.
    const linked = await getAuthUser(() => auth.getUser(doc.id));
    if (linked) {
      if ("senha" in data) {
        if (EXECUTAR) await doc.ref.update({ senha: admin.firestore.FieldValue.delete() });
        report.senhaRemovida.push(nome);
      } else {
        report.jaOk.push(nome);
      }
      continue;
    }

    const usuario = String(data.usuario || "").trim().toLowerCase();
    const senha = String(data.senha || "").trim();

    if (!USERNAME_RE.test(usuario)) {
      report.pendentes.push(`${nome}: usuário "${data.usuario || ""}" inválido (use 3-40 caracteres: a-z, 0-9, ponto, hífen, sublinhado). Corrija o campo "usuario" no console e rode de novo.`);
      continue;
    }
    if (senha.length < MIN_PASSWORD) {
      report.pendentes.push(`${nome} (@${usuario}): senha com menos de ${MIN_PASSWORD} caracteres, que o Firebase Auth não aceita. Troque o campo "senha" no console por uma de ${MIN_PASSWORD}+ caracteres e rode de novo.`);
      continue;
    }

    const email = `${usuario}@${STUDENT_EMAIL_DOMAIN}`;
    let user = await getAuthUser(() => auth.getUserByEmail(email));

    if (user) {
      const target = await db.collection("alunos").doc(user.uid).get();
      if (target.exists) {
        report.pendentes.push(`${nome} (@${usuario}): já existe outro aluno com esse usuário (${target.data().nome || user.uid}). Troque o usuário de um deles e rode de novo.`);
        continue;
      }
    }

    if (!EXECUTAR) {
      report.migrados.push(`${nome} (@${usuario})`);
      continue;
    }

    if (!user) {
      user = await auth.createUser({ email, password: senha, displayName: nome });
    }

    const { senha: _removida, ...semSenha } = data;
    await copyStudent(doc.ref, db.collection("alunos").doc(user.uid), { ...semSenha, usuario });
    report.migrados.push(`${nome} (@${usuario}) -> ${user.uid}`);
  }

  const verbo = EXECUTAR ? "Migrados" : "Seriam migrados";
  console.log(`\n${verbo} (${report.migrados.length}):`);
  report.migrados.forEach(l => console.log("  - " + l));
  console.log(`\nJá no formato novo (${report.jaOk.length})`);
  if (report.senhaRemovida.length) {
    console.log(`\nCampo "senha" ${EXECUTAR ? "removido" : "seria removido"} (${report.senhaRemovida.length}):`);
    report.senhaRemovida.forEach(l => console.log("  - " + l));
  }
  if (report.pendentes.length) {
    console.log(`\nPENDENTES — precisam de ajuste manual (${report.pendentes.length}):`);
    report.pendentes.forEach(l => console.log("  - " + l));
    process.exitCode = 1;
  }
}

main().catch(err => {
  console.error("Falha na migração:", err);
  process.exit(1);
});
