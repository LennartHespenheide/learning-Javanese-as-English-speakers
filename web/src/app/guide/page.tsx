import Link from "next/link";
import type { Metadata } from "next";
import { Noto_Sans_Javanese } from "next/font/google";
import { courseSource } from "@/lib/course";
import { Say } from "@/components/Say";
import { Figure } from "@/components/Figure";

const javanese = Noto_Sans_Javanese({ subsets: ["javanese"], weight: "400" });

export const metadata: Metadata = { title: "Guide" };

function Part({ id, title, children, aside }: { id: string; title: string; children: React.ReactNode; aside?: React.ReactNode }) {
  return (
    <section id={id} className="scroll-mt-20 border-t border-line pt-10">
      <h2 className="mb-5 font-display text-4xl font-extrabold tracking-tight">{title}</h2>
      <div className={aside ? "grid gap-8 lg:grid-cols-[minmax(0,1fr)_13rem]" : ""}>
        <div className="max-w-prose space-y-4 text-[1.05rem] leading-relaxed">{children}</div>
        {aside && <div className="space-y-6">{aside}</div>}
      </div>
    </section>
  );
}

const J = ({ children }: { children: string }) => <Say>{children}</Say>;
const H = ({ children }: { children: React.ReactNode }) => <h3 className="pt-4 font-display text-xl font-bold">{children}</h3>;
const ph = (src: string, alt: string, caption: string) => ({ src: `/images/${src}`, alt, caption, placeholder: true });

// Common words by speech level. Krama inggil only where a separate honorific word exists.
const LEVELS: [string, string, string, string][] = [
  ["yes", "iya", "inggih", "–"],
  ["no, not", "ora", "mboten", "–"],
  ["I", "aku", "kula", "–"],
  ["you", "kowé", "sampéyan", "panjenengan"],
  ["what", "apa", "menapa / punapa", "–"],
  ["where", "ngendi", "pundi", "–"],
  ["this", "iki", "menika / punika", "–"],
  ["already", "wis", "sampun", "–"],
  ["will, want", "arep", "badhé", "kersa"],
  ["eat", "mangan", "nedha", "dhahar"],
  ["go", "lunga", "kesah", "tindak"],
  ["sleep", "turu", "tilem", "saré"],
  ["see", "ndeleng", "ningali", "mirsani"],
  ["sick", "lara", "sakit", "gerah"],
  ["house", "omah", "griya", "dalem"],
  ["name", "jeneng", "nama", "asma"],
];

export default function GuidePage() {
  return (
    <div className="space-y-14">
      <header>
        <h1 className="font-display text-5xl font-extrabold tracking-tight">Guide</h1>
        <p className="mt-4 max-w-prose text-lg text-muted">
          The things that hold in every lesson: how polite Javanese works, how it sounds and how it&rsquo;s written. Come
          back to it whenever a lesson mentions it. Grammar is explained inside each lesson, and the words you keep are
          in your review. Tap an underlined word to hear it.
        </p>
      </header>

      <Part id="levels" title="Polite and everyday Javanese" aside={<>
        <Figure pic={ph("img-gen-adc379f35134.jpg", "Wayang kulit shadow puppets", "Wayang kulit grew up at the royal courts, where refined Krama was spoken.")} />
        <Figure pic={ph("img-L02-0f8df886cfd7.jpg", "Illustration of a Javanese couple in traditional dress", "Respect for age and status shapes how people speak.")} />
      </>}>
        <p>
          Javanese changes its words depending on who you are talking to. The same sentence can be said in different
          <em> speech levels</em>, and choosing the right one is part of being polite. Even many Javanese only master
          everyday Javanese and a basic polite level, so people who use the levels well are highly respected.
        </p>
        <H>The three levels</H>
        <ul className="list-disc space-y-2 pl-5">
          <li>
            <J>Ngoko</J>: everyday, informal Javanese. Used between friends and close family, and by older or
            higher-status people speaking to younger or lower-status people. It is what most Javanese speak at home.
          </li>
          <li>
            <J>Madya</J> (&ldquo;middle&rdquo;): between the two, for example with strangers at the market when you do not
            want to sound too formal or too familiar.
          </li>
          <li>
            <J>Krama</J>: polite and formal. Used by younger people to elders, to superiors, between adults who are not
            close, and in speeches and announcements. <strong>This course teaches Krama</strong>: as a guest and a
            learner it is always the safe choice.
          </li>
        </ul>
        <H>Honouring others, humbling yourself</H>
        <p>
          On top of the levels there are special words. <J>Krama inggil</J> (&ldquo;high Krama&rdquo;) words honour the
          person you talk to or about: their actions, body, house and family. <J>Krama andhap</J> (&ldquo;low Krama&rdquo;)
          words humble your own actions towards a respected person, for example <J>matur</J> (to say something to them)
          or <J>sowan</J> (to visit them). The golden rule: <strong>never use krama inggil for yourself</strong>.
          <J> Panjenengan</J> (&ldquo;you&rdquo;) is the krama inggil word you will hear most.
        </p>
        <H>It is not symmetric</H>
        <p>
          A younger person speaks Krama to an older one, who may answer in Ngoko. For example a child asks
          <J> Bapak kersa dhahar?</J> (&ldquo;Would you like to eat, father?&rdquo;, with krama inggil <em>kersa, dhahar</em>),
          and the father may answer <J>Iya, aku arep mangan</J> (Ngoko). Two adults of equal status who are not close would
          both say <J>Inggih, kula badhé nedha</J> (&ldquo;Yes, I will eat&rdquo;, Krama). In Lesson 1 you hear the
          difference: Pak Harto and Pak Susilo greet each other in Krama as neighbours, and in the scene &ldquo;Old
          friends&rdquo; the same two men chat in Ngoko.
        </p>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[20rem] text-left text-sm">
            <thead className="text-xs uppercase tracking-wide text-muted">
              <tr>
                <th className="py-2 pr-3 font-semibold">English</th>
                <th className="py-2 pr-3 font-semibold">Ngoko</th>
                <th className="py-2 pr-3 font-semibold text-accent-strong">Krama</th>
                <th className="py-2 font-semibold">Krama inggil</th>
              </tr>
            </thead>
            <tbody>
              {LEVELS.map(([en, ng, kr, ki]) => (
                <tr key={en} className="border-t border-line">
                  <td className="py-2 pr-3 text-muted">{en}</td>
                  <td lang="jv" className="jv py-2 pr-3 font-medium">{ng}</td>
                  <td lang="jv" className="jv py-2 pr-3 text-accent-strong">{kr}</td>
                  <td lang="jv" className="jv py-2 font-medium">{ki}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-sm text-muted">
          Krama inggil words are for other people only: you say <J>kula nedha</J> (I eat) but <J>Bapak dhahar</J>
          (Father eats). <J>Sampéyan</J> is the everyday polite &ldquo;you&rdquo;; <J>panjenengan</J> is more respectful.
        </p>
      </Part>

      <Part id="pronunciation" title="How it sounds">
        <p className="text-muted">
          Copy the rhythm and melody of what you hear rather than the spelling. These tips explain the sounds that
          surprise English speakers. Tap a word to hear it.
        </p>
        <H>Vowels</H>
        <ul className="list-disc space-y-2 pl-5">
          <li>
            <J>a</J> at the end of a word sounds like the <em>o</em> in British &ldquo;law&rdquo;: <J>sanga</J> (nine) sounds
            like &ldquo;songo&rdquo;. The <J>a</J> before it changes too if both are in open syllables: <J>menapa</J> sounds like
            &ldquo;menopo&rdquo;, <J>para</J> like &ldquo;poro&rdquo;, and the name of the language, <J>Basa Jawa</J>, like
            &ldquo;boso Jowo&rdquo;. Elsewhere <J>a</J> is a normal &ldquo;a&rdquo;: <J>sakit</J>, <J>kamar</J>.
          </li>
          <li>
            <J>e</J> stands for three sounds. Most often it is short and weak like the <em>a</em> in &ldquo;about&rdquo;
            (<J>enem</J> six, <J>seni</J> art). It can also be a closed <J>é</J> as in &ldquo;café&rdquo; (<J>saté</J>) or an
            open <J>è</J> as in &ldquo;bed&rdquo; (<J>sèket</J> fifty, which sounds a bit like &ldquo;second&rdquo; without the
            <em> d</em>). Dictionaries write the accents; everyday spelling usually leaves them out, so listen.
          </li>
          <li>
            <J>i</J> and <J>u</J> are a little more open before a final consonant, as in &ldquo;sit&rdquo; and
            &ldquo;put&rdquo;: <J>dinten</J>, <J>kakung</J>. <J>o</J> is usually open, as in &ldquo;dog&rdquo;: <J>atos</J>.
          </li>
        </ul>
        <H>Consonants</H>
        <ul className="list-disc space-y-2 pl-5">
          <li>
            <J>t</J> and <J>d</J> are said with the tongue against the back of the upper teeth (as in Spanish or Italian).
            <J> th</J> and <J>dh</J> are different sounds, not like English &ldquo;the&rdquo;: curl the tip of your tongue back
            and say t or d (<J>kenthang</J> potato, <J>sendhok</J> spoon). Mixing them up can change a word.
          </li>
          <li>
            <J>b, d, dh, j, g</J> are the &ldquo;heavy&rdquo; sounds of Javanese. They are softer and breathier than in
            English, and the vowel after them sounds a little lower and breathy: <J>griya</J>, <J>badhé</J>,
            <J> dinten</J>. Relax your throat rather than pushing the sound.
          </li>
          <li>
            <J>p, t, k</J> have no puff of air after them (unlike English &ldquo;pin&rdquo;, &ldquo;tin&rdquo;).
            Hold your hand in front of your mouth: it should stay still.
          </li>
          <li>
            <J>k</J> at the end of a word is a short catch in the throat, not a full k: <J>bapak</J>, <J>enak</J>.
          </li>
          <li>
            <J>ng</J> is one sound, as in &ldquo;singer&rdquo;, and can start a word: <J>ngunjuk</J> (to drink), <J>ngajeng</J> (in front).
            <J> ny</J> is like the <em>ñ</em> in Spanish &ldquo;señor&rdquo;: <J>nyuwun</J>.
          </li>
          <li>
            Many words start with <J>m</J> or <J>n</J> before another consonant. Say them as one smooth sound, without a
            vowel in between: <J>mbak</J>, <J>ndalu</J>, <J>mboten</J>.
          </li>
        </ul>
        <H>Rhythm</H>
        <p>
          Javanese has no strong word stress like English. Keep the syllables fairly even, with a light emphasis near the
          end of a word or phrase, as in <J>Sugeng ndalu</J>.
        </p>
      </Part>

      <Part id="spelling" title="How it’s written">
        <p>
          The app writes standard modern Javanese: <J>kula</J>, <J>punika</J>, <J>menapa</J>. You&rsquo;ll often see the
          same words written as they sound, <em>kulo</em>, <em>puniko</em>, <em>nopo</em>, in messages, on signs and in
          older course books. Both are understood. The <em>o</em> spellings just show how the final <em>a</em> is
          pronounced (see Vowels above).
        </p>
        <p>
          Dictionaries mark the three kinds of <em>e</em> with accents (<em>é</em>, <em>è</em>); everyday writing mostly
          leaves them out. Short everyday forms like <em>niki</em> for <J>menika</J> are spoken style, not spelling
          mistakes.
        </p>
        <H>Aksara Jawa</H>
        <p>
          Javanese also has its own script, <em>Aksara Jawa</em> or <em>hanacaraka</em>. You&rsquo;ll see it on street signs
          in Yogyakarta and Solo, under the Latin name. Each letter is a consonant with a built-in <em>a</em>, and words run
          together without spaces:
        </p>
        <p className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
          <span lang="jv-Java" className={`${javanese.className} text-5xl leading-normal`}>ꦧꦱꦗꦮ</span>
          <span className="text-muted">basa Jawa</span>
        </p>
        <p className="text-sm text-muted">This course uses the Latin alphabet.</p>
      </Part>

      <Part id="app" title="Using keminter">
        <ol className="list-decimal space-y-2 pl-5">
          <li>New to Indonesia? Start with <Link href="/introduction" className="font-semibold text-accent-strong underline-offset-2 hover:underline">Indonesia, Java and Javanese</Link>.</li>
          <li>Each lesson has three steps: listen to the scenes, understand how they work, then practise.</li>
          <li>Tap the bookmark next to anything you want to remember. In reading texts, tap a word with a dotted line to see its meaning and keep it.</li>
          <li>Come back daily: Review shows what is due, spaced out so you remember it long term.</li>
        </ol>
      </Part>

      <Part id="about" title="About the course">
        <p className="text-muted">{courseSource}</p>
        <p className="text-muted">
          The scenes, some English translations and a short list of core words were added or corrected for this app and are
          being checked by a native speaker. If something looks wrong, please tell us.
        </p>
        <p className="text-muted">
          Without an account, your review is stored in this browser only. With an account, we store your email address and
          your review cards so they sync across devices. A full privacy policy will be published before launch.
        </p>
      </Part>
    </div>
  );
}
