import {test, expect} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
for (const route of ['/newsdesk/', '/stories/story_56666e9c6c86e976-ebola-virus-disease.html']) {
  for (const width of [390,768,1440]) {
    test(`imported publication ${width}px ${route}`,async({page, browserName})=>{
      await page.setViewportSize({width,height:1000});
      await page.goto(route);
      if(route==='/newsdesk/'){
        await expect(page.getByRole('heading',{name:'Lead Outbreak Files'})).toBeVisible();
        await expect(page.getByRole('heading',{name:'Explore the desk'})).toBeVisible();
        await expect(page.getByRole('link',{name:'Outbreak terminal'})).toHaveAttribute('href','/newsdesk/outbreaks/');
        await expect(page.locator('.newsdesk-link-grid a')).toHaveCount(9);
        await expect(page.locator('#outbreak-terminal')).toHaveCount(0);
      }
      const navigation=page.locator('.eoe-shell-nav');
      await expect(navigation.locator('nav a')).toHaveText(['Essays','Writing','Exhibits','Newsdesk','About','Search']);
      expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      const header=await navigation.boundingBox(),title=await page.locator('h1').first().boundingBox();
      expect(header.y+header.height).toBeLessThanOrEqual(title.y);
      await page.keyboard.press(browserName === 'webkit' && process.platform === 'darwin' ? 'Alt+Tab' : 'Tab');
      await expect(page.locator('.eoe-import-skip')).toBeFocused();
      await page.keyboard.press('Enter');
      await expect(page.locator('#eoe-import-main')).toBeFocused();
      if(width===390){
        const result=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze();
        expect(result.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))}))).toEqual([]);
      }
      await page.screenshot({path:`output/playwright/after/${width}-${route.replaceAll('/','-')}.png`,fullPage:true});
    });
  }
}

test('older briefings and long story filters fit phones and short tablets', async ({page}) => {
  const routes = [
    ...['05', '06', '07', '08', '09'].map(day => '/newsdesk/2026/05/2026-05-' + day + '.html'),
    '/stories/story_56666e9c6c86e976-ebola-virus-disease.html',
  ];
  for (const route of routes) {
    const response = await page.goto(route);
    expect(response.ok(), route).toBe(true);
    for (const width of [320, 390, 768, 1024, 1280]) {
      await page.setViewportSize({width, height: 720});
      const layout = await page.evaluate(() => {
        const root = document.documentElement;
        const controls = [...document.querySelectorAll(
          '.filter-chip, .view-button, .filter-input, .filter-select',
        )].filter(el => el.getBoundingClientRect().width > 0);
        return {
          overflow: root.scrollWidth - root.clientWidth,
          controls: controls.length,
          clipped: controls.filter(el => {
            const box = el.getBoundingClientRect();
            const parent = el.closest('.filter-group')?.getBoundingClientRect();
            return box.x < -1 || box.right > root.clientWidth + 1 ||
              (parent && box.right > parent.right + 1) ||
              (innerWidth <= 760 && box.height < 44);
          }).map(el => el.className),
        };
      });
      expect(layout.overflow, route + ' at ' + width).toBeLessThanOrEqual(1);
      expect(layout.clipped, route + ' at ' + width).toEqual([]);
      if (route.startsWith('/stories/')) expect(layout.controls).toBeGreaterThan(0);
    }
  }
});
