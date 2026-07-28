<template>
  <main class="forbidden" role="alert">
    <p class="forbidden__code">403</p>
    <div class="forbidden__illustration" aria-hidden="true">
      <span class="forbidden__lock">⌑</span>
    </div>
    <h1>当前账号不能访问</h1>
    <p>没有访问权限。您当前账号不能访问此页面，如有需要，请联系管理员申请相应权限。</p>
    <RouterLink to="/">返回我的首页</RouterLink>
  </main>
</template>

<style scoped>
.forbidden {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-height: 100vh;
  gap: 14px;
  padding: 42px 24px 80px;
  text-align: center;
  background: #fff;
}
.forbidden__code {
  margin: 0;
  color: #25211e;
  font-size: 17px;
  font-weight: 650;
}
.forbidden__illustration {
  display: grid;
  width: 170px;
  height: 170px;
  margin: 44px 0 18px;
  place-items: center;
  background: radial-gradient(circle, #f7f1ed 0 48%, transparent 49%);
}
.forbidden__lock {
  color: #6d6965;
  font-family: Georgia, serif;
  font-size: 100px;
  font-weight: 400;
}
.forbidden h1,
.forbidden p {
  margin: 0;
}
.forbidden h1 {
  font-size: 20px;
}
.forbidden p {
  max-width: 340px;
  color: #817a74;
  font-size: 13px;
  line-height: 1.75;
}
.forbidden a {
  width: min(100%, 360px);
  margin-top: auto;
  padding: 13px 18px;
  color: #fff;
  background: #d7470b;
  border-radius: 7px;
  font-weight: 650;
  text-decoration: none;
}
</style>
