# MR – Centro de Desenvolvimento e Aperfeiçoamento Motor

Sistema web (um único `index.html`) para alunos e professores: check-in/check-out, avaliações físicas, ficha de treino, pagamentos e relatórios. Usa Firebase Auth + Firestore.

## Como funciona o acesso

| Perfil | Como entra | O que define o perfil |
|---|---|---|
| **Administrador** | E-mail e senha | Existir o documento `admins/{uid}` no Firestore |
| **Aluno** | Usuário e senha | Existir o documento `alunos/{uid}` (o ID é o uid do aluno) |

- O aluno digita só o usuário (ex.: `maria.silva`). Por baixo, o Firebase Auth usa um e-mail interno `maria.silva@alunos.mracademia-529b0.firebaseapp.com`. Esse endereço nunca aparece na tela e nunca recebe mensagens.
- **Nenhuma senha fica no Firestore nem no navegador.** O Firebase Auth cuida das senhas.
- Só o administrador cadastra alunos, pela tela Home ou pelo botão "+ Novo Aluno".
- O aluno pode trocar a própria senha na Área do Aluno.
- Para o administrador trocar o usuário ou redefinir a senha de um aluno, é preciso publicar a Cloud Function `definirCredenciaisAluno` (passo 5).

## Passo a passo: projeto Firebase novo, hospedado no Firebase Hosting

O site passa a ter endereço próprio (`https://mracademia-529b0.web.app`). Os dados do projeto antigo são copiados para o novo, e o projeto antigo não é alterado.

### 1. Criar o projeto (Console do Firebase, com a conta nova)
1. Em [console.firebase.google.com](https://console.firebase.google.com), clique em **Adicionar projeto**, dê um nome e crie. O Google Analytics pode ficar desativado. Anote o **ID do projeto**.
2. Na página do projeto, clique no ícone **`</>`** (Web), dê um apelido, marque **"Configurar o Firebase Hosting"** e registre. Copie o bloco `firebaseConfig`.
3. Abra **Authentication**, clique em **Vamos começar**, depois em **E-mail/senha**, e ative.
4. Abra **Firestore Database**, clique em **Criar banco de dados**, escolha o local `southamerica-east1 (São Paulo)` e o **modo de produção**. O local não pode ser trocado depois.
5. Em **Authentication → Users → Adicionar usuário**, crie a sua conta de administrador e copie o **UID**.
6. Em **Firestore**, clique em **Iniciar coleção** com o nome `admins`. O **ID do documento** é o UID copiado. Adicione um campo `nome` com o seu nome e salve.

### 2. Colocar a configuração nova no código
No `index.html`, substitua o bloco `const firebaseConfig = { ... }` pelo bloco copiado no passo 1.2. Nada mais precisa mudar, porque o domínio interno dos alunos é calculado a partir do `projectId`.

### 3. Preparar o seu computador (uma vez)
1. Instale o [Node.js LTS](https://nodejs.org).
2. Num terminal:
   ```bash
   npm install -g firebase-tools
   ```
   ```bash
   firebase login
   ```
   Faça login com a **conta nova**.
3. Baixe este repositório: no GitHub, clique em **Code → Download ZIP** e descompacte.

### 4. Copiar os alunos do projeto antigo
1. Baixe a **chave de conta de serviço** de cada projeto: **⚙️ Configurações do projeto → Contas de serviço → Gerar nova chave privada**.
   - No projeto **antigo**, logado com a conta antiga, salve como `antigo.json`.
   - No projeto **novo**, logado com a conta nova, salve como `novo.json`.

   Salve fora da pasta do repositório e nunca envie esses arquivos ao GitHub.
2. Na pasta `scripts`:
   ```bash
   npm install
   ```
   ```bash
   node migrar-alunos.js --chave-origem=/caminho/antigo.json --chave-destino=/caminho/novo.json
   ```
   Isso é só uma **simulação**. Se estiver tudo certo, rode de novo com `--executar` no final.
3. Alunos listados em **PENDENTES** precisam de ajuste no projeto **antigo**:
   - senha com menos de 6 caracteres;
   - usuário com espaço ou acento;
   - usuário repetido.

   Corrija e rode de novo. O que já foi copiado é ignorado.
4. Apague os dois arquivos de chave.

### 5. Publicar as regras e o site
Na raiz do repositório:
```bash
firebase deploy --only firestore:rules,hosting --project mracademia-529b0
```
O site fica no ar em `https://mracademia-529b0.web.app`.

### 6. Testar
- Entre como administrador.
- Numa janela anônima, entre como um aluno com o usuário e a senha de antes.
- Faça um check-in.

### 7. Trocar o link no Google Sites e desligar o antigo
1. No Google Sites, troque o bloco incorporado por um **botão** ("Acessar o sistema") com o link `https://mracademia-529b0.web.app`. Publique o site.
2. **Desligue o projeto antigo**, que ainda guarda as senhas em texto puro. No console do projeto antigo, em **Firestore → Regras**, publique:
   ```
   rules_version = '2';
   service cloud.firestore {
     match /databases/{database}/documents {
       match /{document=**} { allow read, write: if false; }
     }
   }
   ```
   Depois de algumas semanas com o sistema novo funcionando, exclua o projeto antigo (**Configurações do projeto → Excluir projeto**).

### 8. (Opcional) Cloud Function de credenciais
Permite que o administrador troque o usuário ou redefina a senha de um aluno. Exige o plano **Blaze**.
```bash
cd functions
```
```bash
npm install
```
```bash
cd ..
```
```bash
firebase deploy --only functions --project mracademia-529b0
```

### Atualizações futuras
Depois de alterar o `index.html`, publique de novo:
```bash
firebase deploy --only hosting --project mracademia-529b0
```

## Estrutura

```
index.html              aplicação (HTML + JS)
firestore.rules         regras de acesso ao banco
firebase.json           configuração do Firebase CLI
functions/              Cloud Function definirCredenciaisAluno
scripts/migrar-alunos.js  migração única dos alunos antigos
```

## Domínio interno dos alunos

O e-mail interno dos alunos é `<usuario>@alunos.mracademia-529b0.firebaseapp.com`. O `index.html`, a Cloud Function e o script de migração calculam esse domínio sozinhos a partir do ID do projeto, então não há nada para manter sincronizado.
