import { chromium } from "playwright-core";
import { mkdirSync } from "node:fs";
import { strict as assert } from "node:assert";
const browser = await chromium.launch({
  channel: process.env.BROWSER || "chrome",
});
const dir = "../evidence";
mkdirSync(dir, { recursive: true });
const page = await browser.newPage({
  viewport: { width: 1440, height: 900 },
  reducedMotion: "reduce",
});
page.setDefaultTimeout(7500);
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
const click = (name) => page.getByRole("button", { name, exact: true }).click();
const shot = async (name) => {
  await page.evaluate(() => document.fonts.ready);
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.screenshot({ path: dir + "/" + name + ".png" });
};
try {
  await page.goto(process.env.FORMA_URL || "http://127.0.0.1:8074");
  await page.locator(".detail").waitFor();
  await shot("desktop");
  const selected = await page.locator(".quote").first().textContent();
  await page.locator(".quote").first().click();
  await page.locator(".source mark").waitFor();
  assert.equal(
    await page.locator(".source mark").textContent(),
    selected.split("»")[0].slice(1),
  );
  await shot("source");
  await click("Сравнить");
  await page.locator(".twins").first().waitFor();
  await shot("compare");
  await click("История");
  await click("Разбор резюме");
  await page.getByLabel("Поиск").fill("неттакогокандидата");
  await click("Сбросить фильтры");
  await click("В избранное");
  await click("Фильтр по этапу");
  await page.getByLabel("Фильтр этапа").selectOption("star");
  assert.equal(await page.locator(".profile").count(), 1);
  await page.getByLabel("Поиск").fill("Анна");
  await page.getByLabel("Сортировка").selectOption("name");
  assert.equal(await page.locator(".profile").count(), 1);
  await shot("filters");
  await click("В избранное");
  await click("Сбросить фильтры");
  await page.getByLabel("Сортировка").selectOption("score");
  assert.equal(
    await page.locator(".profile strong").first().innerText(),
    "100%",
  );
  await page.getByLabel("Сортировка").selectOption("date");
  await click("Вакансии");
  await shot("vacancies");
  await click("Аналитика");
  await shot("analytics");
  await click("Подбор");
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("mobile");
  await page.locator(".profile").first().click();
  await shot("detail");
  await click("К откликам");
  await page.setViewportSize({ width: 1440, height: 900 });
  await click("Войти");
  await click("Создать аккаунт");
  await page.getByLabel("Имя пользователя").fill("Учебный отдел");
  await shot("register");
  await page.getByLabel("Пароль").fill("local-ui-check");
  await click("Зарегистрироваться");
  await page.getByText("Создайте первую вакансию").waitFor();
  await shot("personal");
  await click("Новая вакансия");
  await page.getByLabel("Название вакансии").fill("Логист");
  await page.getByLabel("Требования, до 20 пунктов").fill("Excel, 1С");
  await shot("new-job");
  await click("Сохранить");
  await click("Загрузить резюме");
  await page.locator("[type=file]").setInputFiles({
    name: "resume.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("Опыт работы 3 года. Веду реестр поставок в Excel."),
  });
  await page.getByLabel("Имя кандидата").fill("Илья Лебедев");
  await page.waitForFunction(() =>
    document.querySelector("textarea")?.value.includes("Excel"),
  );
  assert.equal(
    await page.getByRole("textbox", { name: "Опыт", exact: true }).inputValue(),
    "3 года",
  );
  await page
    .getByRole("textbox", { name: "Опыт", exact: true })
    .fill("3 года 2 месяца");
  await shot("upload");
  await click("Проверить резюме");
  await page.getByRole("heading", { name: "Илья Лебедев" }).waitFor();
  assert.equal(await page.locator(".coverage strong").textContent(), "50%");
  await shot("before");
  await click("Вакансии");
  await click("Изменить Логист");
  await page.getByLabel("Требования, до 20 пунктов").fill("Excel");
  await shot("edit");
  await click("Сохранить");
  await page.locator(".coverage strong").filter({ hasText: "100%" }).waitFor();
  await shot("after");
  await page.getByLabel("Этап подбора").selectOption({ label: "Интервью" });
  await page.waitForFunction(() =>
    document
      .querySelector(".detail select")
      ?.selectedOptions[0].textContent.includes("Интервью"),
  );
  await click("История");
  await page.locator(".detail h4").filter({ hasText: "Новый" }).waitFor();
  await shot("history");
  await click("Аналитика");
  await page
    .locator(".stat")
    .filter({ hasText: "Интервью" })
    .getByText("1", { exact: true })
    .waitFor();
  await shot("summary");
  await click("Выйти");
  await page.getByText("Демо-данные").waitFor();
  assert.deepEqual(errors, []);
  console.log(
    "OK: desktop, mobile, evidence, history, comparison, filters, registration, vacancy, upload, matching, stages, analytics, logout",
  );
} finally {
  await browser.close();
}
