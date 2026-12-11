# MR – Centro de Desenvolvimento e Aperfeiçoamento Motor

Sistema web (um único `index.html`) para alunos e professores: check-in/check-out, avaliações físicas, ficha de treino, pagamentos e relatórios. Usa Firebase Auth + Firestore.

## Como funciona o acesso

| Perfil | Como entra | O que define o perfil |
|---|---|---|
| **Administrador** | E-mail e senha | Existir o documento `admins/{uid}` no Firestore |
| **Aluno** | Usuário e senha | Existir o documento `alunos/{uid}` (o ID é o uid do aluno) |

- O aluno digita só o usuário (ex.: `maria.silva`). Por baixo, o Firebase Auth usa um e-mail interno `maria.silva@alunos.mr-academia-c2c59.firebaseapp.com`. Esse endereço nunca aparece na tela e nunca recebe mensagens.
- **Nenhuma senha fica no Firestore nem no navegador.** O Firebase Auth cuida das senhas.
- Só o administrador cadastra alunos, pela tela Home ou pelo botão "+ Novo Aluno".
- O aluno pode trocar a própria senha na Área do Aluno.
- Para o administrador trocar o usuário ou redefinir a senha de um aluno, é preciso publicar a Cloud Function `definirCredenciaisAluno` (passo 5).

## Passo a passo para colocar no ar

Faça os passos na ordem. **Os passos 1 a 4 precisam ser feitos juntos**: a versão nova do site não funciona com os dados antigos e vice-versa.

### 0. Backup

No [Console do Firebase](https://console.firebase.google.com/project/mr-academia-c2c59/firestore), exporte o Firestore ou, no mínimo, anote os alunos cadastrados.

### 1. Ative o login por e-mail/senha

Console → **Authentication → Sign-in method**:
- **E-mail/senha**: ativado.
- **Anônimo**: pode **desativar**, porque não é mais usado.

Em **Authentication → Settings → User actions**, desmarque **"Enable create (sign-up)"**, se a opção estiver disponível no seu plano. Assim ninguém cria conta por fora do sistema. Mesmo sem isso, as regras do passo 3 impedem que uma conta desconhecida veja qualquer dado.

### 2. Crie o seu documento de administrador

1. Em **Authentication → Users**, copie o **UID** da sua conta de administrador. Se ainda não existir, crie a conta com **Add user**.
2. Em **Firestore**, crie a coleção `admins` com um documento cujo **ID é esse UID**. O documento pode ficar vazio ou ter um campo `nome`.

Repita para cada professor que deve ter acesso de administrador.

### 3. Publique as regras do Firestore

Escolha uma das formas:
- **Pelo console:** Firestore → **Regras** → cole o conteúdo de [`firestore.rules`](firestore.rules) → **Publicar**.
- **Pela linha de comando** (instale com `npm install -g firebase-tools` e faça `firebase login`), na raiz deste repositório:
  ```bash
  firebase deploy --only firestore:rules
  ```

### 4. Migre os alunos já cadastrados

Os alunos antigos têm a senha gravada no Firestore e não têm login no Firebase Auth. O script [`scripts/migrar-alunos.js`](scripts/migrar-alunos.js) cria o login de cada um **com o mesmo usuário e a mesma senha**, move a ficha (com acessos, avaliações e pagamentos) para o novo ID e apaga o campo `senha`.

1. Console → ⚙️ **Configurações do projeto → Contas de serviço → Gerar nova chave privada**. Salve o arquivo **fora** deste repositório e nunca o envie ao GitHub.
2. Rode:
   ```bash
   cd scripts
   npm install
   export GOOGLE_APPLICATION_CREDENTIALS=/caminho/para/chave.json
   node migrar-alunos.js            # simulação: só mostra o que faria
   node migrar-alunos.js --executar # aplica
   ```
3. O script lista em **PENDENTES** os alunos que precisam de ajuste manual:
   - **Senha com menos de 6 caracteres:** o Firebase Auth não aceita. Troque o campo `senha` desse aluno no console por uma de 6 ou mais caracteres, rode de novo e avise o aluno.
   - **Usuário com espaço, acento ou maiúscula:** corrija o campo `usuario` (só `a-z`, `0-9`, `.`, `-` e `_`) e rode de novo.
   - **Usuário repetido:** troque o usuário de um dos alunos.

   Pode rodar o script quantas vezes quiser: o que já foi migrado é ignorado.
4. Depois, apague o arquivo da chave privada.

### 5. (Opcional) Publique a Cloud Function de credenciais

Necessária só para o administrador **trocar o usuário ou redefinir a senha** de um aluno pela aba "Perfil & Senha". Cadastro, login e troca de senha pelo próprio aluno funcionam sem ela.

> Cloud Functions exigem o plano **Blaze** (pago por uso). Para um uso como este, o custo costuma ficar dentro da cota gratuita.

```bash
cd functions && npm install && cd ..
firebase deploy --only functions
```

Sem a função publicada, o painel avisa que ela não está disponível. Como alternativa, o administrador pode excluir o aluno em **Authentication → Users** e cadastrá-lo de novo pelo sistema, mas isso cria uma ficha nova, sem o histórico.

### 6. Publique o site

Envie o `index.html` atualizado para onde o site já está hospedado, ou use o Firebase Hosting:
```bash
firebase deploy --only hosting
```

## Estrutura

```
index.html              aplicação (HTML + JS)
firestore.rules         regras de acesso ao banco
firebase.json           configuração do Firebase CLI
functions/              Cloud Function definirCredenciaisAluno
scripts/migrar-alunos.js  migração única dos alunos antigos
```

## Constantes que precisam ficar iguais

O domínio do e-mail interno dos alunos (`alunos.mr-academia-c2c59.firebaseapp.com`) aparece em três lugares: `index.html` (`STUDENT_EMAIL_DOMAIN`), `functions/index.js` e `scripts/migrar-alunos.js`. Se mudar em um, mude nos três.
