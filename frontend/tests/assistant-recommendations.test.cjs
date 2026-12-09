const { test } = require('node:test')
const { deepEqual, equal, match } = require('node:assert/strict')
const { buildLocalAssistantReply, recentRecommendationPreferences, recommendationIntent } = require('../src/utils/assistant.ts')

test('offline chat and explanations do not generate cards or recommendation prompts', () => {
  for (const query of ['你好', '谢谢', '猫眼和镜面有什么区别？', '猫眼怎么做？', '推荐一款手机']) {
    const reply = buildLocalAssistantReply(query, [null], ['1'], '通勤美甲')
    deepEqual(reply.cards, [])
    deepEqual(reply.followups, [])
  }
  match(buildLocalAssistantReply('猫眼和镜面有什么区别？', []).content, /磁/)
})

test('offline selection considers the current task and recent recommendations', () => {
  for (const query of ['黄皮适合什么颜色？', '短甲做什么显手长？', '婚礼做什么款好？',
    '猫眼和镜面哪个更适合我通勤？', '帮我找几款美甲', '我想要一套草莓美甲', '婚礼美甲，温柔一点']) {
    equal(recommendationIntent(query, false), 'recommend', query)
  }
  equal(recommendationIntent('浅一点，别带亮片', true), 'recommend')
  equal(recommendationIntent('想更显白', true), 'recommend')
  equal(recommendationIntent('换一批', false), 'text')
  equal(recommendationIntent('第二款是猫眼吗？', true), 'reference')
  equal(recommendationIntent('只给建议，不要卡片，黄皮适合什么颜色', true), 'text')
})

test('offline recommendations avoid padding with unrelated or excluded styles', () => {
  const posts = [
    { id: 'plain', title: '裸粉', caption: '', tags: ['通勤'], likes: 1, look: { name: '裸粉', hands: { right: [] } } },
    { id: 'sparkle', title: '碎钻', caption: '', tags: ['通勤'], likes: 2, look: { name: '碎钻', hands: { right: [] } } },
    { id: 'party', title: '派对', caption: '', tags: [], likes: 9999, look: { name: '派对', hands: { right: [] } } },
  ]
  const reply = buildLocalAssistantReply('帮我找几款通勤美甲，别带亮片', posts)
  deepEqual(reply.cards.map((card) => card.postId), ['plain'])
  deepEqual(buildLocalAssistantReply('给我找橙色碎花美甲', posts).cards, [])
  equal(recentRecommendationPreferences(['婚礼做什么美甲', '通勤做什么美甲', '浅一点']), '通勤做什么美甲 浅一点')
})
