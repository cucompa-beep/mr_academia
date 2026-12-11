// Migra os alunos da versão antiga (senha gravada no Firestore) para o Firebase Auth.
//
// Dois modos:
//
//  A) COPIAR DE UM PROJETO PARA OUTRO (projeto antigo -> projeto novo)
//     node migrar-alunos.js --chave-origem=antigo.json --chave-destino=novo.json [--executar]
//     Lê os alunos do projeto antigo, cria o login de cada um no projeto novo
//     (mesmo usuário e mesma senha) e copia a ficha e as subcoleções
//     (acessos, avaliacoes, pagamentos) para alunos/{uid} no projeto novo.
//     O projeto antigo NÃO é alterado.
//
//  B) MIGRAR NO MESMO PROJETO
//     node migrar-alunos.js --chave-destino=chave.json [--executar]
//     Cria o login, move a ficha para alunos/{uid} e apaga o documento antigo
//     e o campo "senha".
//
// Sem --executar, o script só SIMULA e mostra o que faria.
// As chaves são as "chaves privadas de conta de serviço" de cada projeto
// (Console do Firebase > Configurações do projeto > Contas de serviço).
// Nunca envie esses arquivos para o GitHub.

const admin = require("firebase-admin");
const fs = require("fs");
const path = require("path");

const USERNAME_RE = /^[a-z0-9._-]{3,40}$/;
const MIN_PASSWORD = 6;
const SUBCOLLECTIONS = ["acessos", "avaliacoes", "pagamentos"];

function arg(name) {
  const hit = process.argv.find(a => a.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : null;
}

const EXECUTAR = process.argv.includes("--executar");
const chaveDestino = arg("chave-destino");
const chaveOrigem = arg("chave-origem");

function loadKey(file) {
  const full = path.resolve(file);
  if (!fs.existsSync(full)) {
    console.error(`Arquivo de chave não encontrado: ${full}`);
    process.exit(1);
  }
  return JSON.parse(fs.readFileSync(full, "utf8"));
}

function initApp(name, file, fallbackProjectId) {
  if (file) {
    const key = loadKey(file);
    return admin.initializeApp({ credential: admin.credential.cert(key), projectId: key.project_id }, name);
  }
  // Sem arquivo: usa GOOGLE_APPLICATION_CREDENTIALS (ou o emulador, em testes).
  return admin.initializeApp({ projectId: fallbackProjectId }, name);
}

if (!chaveDestino && !process.env.MIGRAR_PROJETO_DESTINO) {
  console.error("Informe a chave do projeto de destino: --chave-destino=caminho/da/chave.json");
  process.exit(1);
}

const destinoApp = initApp("destino", chaveDestino, process.env.MIGRAR_PROJETO_DESTINO);
const origemApp = (chaveOrigem || process.env.MIGRAR_PROJETO_ORIGEM)
  ? initApp("origem", chaveOrigem, process.env.MIGRAR_PROJETO_ORIGEM)
  : destinoApp;

const COPIA_ENTRE_PROJETOS = origemApp !== destinoApp;
const destinoProjectId = destinoApp.options.projectId;
const origemProjectId = origemApp.options.projectId;

if (COPIA_ENTRE_PROJETOS && destinoProjectId === origemProjectId) {
  console.error("As chaves de origem e destino são do mesmo projeto. Para migrar no mesmo projeto, use só --chave-destino.");
  process.exit(1);
}

// Precisa ser igual ao do index.html: "alunos." + projectId + ".firebaseapp.com"
const STUDENT_EMAIL_DOMAIN = `alunos.${destinoProjectId}.firebaseapp.com`;

const dbOrigem = origemApp.firestore();
const dbDestino = destinoApp.firestore();
const authDestino = destinoApp.auth();

async function getAuthUser(fn) {
  try {
    return await fn();
  } catch (err) {
    if (err.code === "auth/user-not-found") return null;
    throw err;
  }
}

async function copyStudent(oldRef, newRef, data, apagarOrigem) {
  const writer = dbDestino.bulkWriter();
  writer.set(newRef, data);
  for (const sub of SUBCOLLECTIONS) {
    const snap = await oldRef.collection(sub).get();
    snap.docs.forEach(d => writer.set(newRef.collection(sub).doc(d.id), d.data()));
  }
  await writer.close();

  if (!apagarOrigem) return;
  const deleter = dbOrigem.bulkWriter();
  for (const sub of SUBCOLLECTIONS) {
    const snap = await oldRef.collection(sub).get();
    snap.docs.forEach(d => deleter.delete(d.ref));
  }
  deleter.delete(oldRef);
  await deleter.close();
}

async function main() {
  console.log(EXECUTAR ? "=== EXECUTANDO A MIGRAÇÃO ===" : "=== SIMULAÇÃO (nada será alterado; use --executar para aplicar) ===");
  console.log(COPIA_ENTRE_PROJETOS
    ? `Copiando alunos de "${origemProjectId}" para "${destinoProjectId}" (o projeto de origem não é alterado).`
    : `Migrando alunos dentro de "${destinoProjectId}".`);

  const snap = await dbOrigem.collection("alunos").get();
  const report = { migrados: [], jaOk: [], senhaRemovida: [], pendentes: [] };

  for (const doc of snap.docs) {
    const data = doc.data();
    const nome = data.nome || "(sem nome)";

    // Mesmo projeto e já no formato novo: o ID do documento é um uid do Auth.
    if (!COPIA_ENTRE_PROJETOS) {
      const linked = await getAuthUser(() => authDestino.getUser(doc.id));
      if (linked) {
        if ("senha" in data) {
          if (EXECUTAR) await doc.ref.update({ senha: admin.firestore.FieldValue.delete() });
          report.senhaRemovida.push(nome);
        } else {
          report.jaOk.push(nome);
        }
        continue;
      }
    }

    const usuario = String(data.usuario || "").trim().toLowerCase();
    const senha = String(data.senha || "").trim();

    if (!USERNAME_RE.test(usuario)) {
      report.pendentes.push(`${nome}: usuário "${data.usuario || ""}" inválido (use 3-40 caracteres: a-z, 0-9, ponto, hífen, sublinhado). Corrija o campo "usuario" no projeto de origem e rode de novo.`);
      continue;
    }

    const email = `${usuario}@${STUDENT_EMAIL_DOMAIN}`;
    let user = await getAuthUser(() => authDestino.getUserByEmail(email));

    if (user) {
      const target = await dbDestino.collection("alunos").doc(user.uid).get();
      if (target.exists) {
        if (COPIA_ENTRE_PROJETOS) {
          // Já copiado numa execução anterior.
          report.jaOk.push(`${nome} (@${usuario})`);
        } else {
          report.pendentes.push(`${nome} (@${usuario}): já existe outro aluno com esse usuário (${target.data().nome || user.uid}). Troque o usuário de um deles e rode de novo.`);
        }
        continue;
      }
    }

    if (!user && senha.length < MIN_PASSWORD) {
      report.pendentes.push(`${nome} (@${usuario}): ${senha ? `senha com menos de ${MIN_PASSWORD} caracteres, que o Firebase Auth não aceita` : "sem senha cadastrada"}. Ajuste o campo "senha" no projeto de origem (${MIN_PASSWORD}+ caracteres) e rode de novo.`);
      continue;
    }

    if (!EXECUTAR) {
      report.migrados.push(`${nome} (@${usuario})`);
      continue;
    }

    if (!user) {
      user = await authDestino.createUser({ email, password: senha, displayName: nome });
    }

    const { senha: _removida, ...semSenha } = data;
    await copyStudent(doc.ref, dbDestino.collection("alunos").doc(user.uid), { ...semSenha, usuario }, !COPIA_ENTRE_PROJETOS);
    report.migrados.push(`${nome} (@${usuario}) -> ${user.uid}`);
  }

  const verbo = EXECUTAR ? "Migrados" : "Seriam migrados";
  console.log(`\n${verbo} (${report.migrados.length}):`);
  report.migrados.forEach(l => console.log("  - " + l));
  console.log(`\nJá migrados anteriormente (${report.jaOk.length})`);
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
